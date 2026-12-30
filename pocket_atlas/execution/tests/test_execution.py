import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adapter import PocketAdapter, MAX_INPUT_BYTES
from workflow import load_workflow, preflight_workflow, run_workflow
from mcp_server import handle
from verify_receipts import verify


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapter = PocketAdapter()

    def test_549_named_routes_bound_and_classified(self):
        self.assertEqual(549, len(self.adapter.routes))
        self.assertEqual("local_compute", self.adapter.route_kinds["math.summary"])
        self.assertEqual("public_read", self.adapter.route_kinds["github.repository"])

    def test_named_local_invocation_returns_proof(self):
        out = self.adapter.invoke_by_name("math.summary", {"values": [1, 2, 3]})
        self.assertEqual("EXECUTED", out["status"])
        self.assertEqual("verified_portable", out["execution_status"])
        self.assertEqual(2, out["result"]["mean"])
        self.assertEqual(64, len(out["result_sha256"]))

    def test_public_route_requires_connection(self):
        out = self.adapter.invoke_by_name("github.repository", {"repo": "python/cpython"})
        self.assertEqual("SETUP_REQUIRED", out["status"])
        self.assertFalse(out["attempted"])

    def test_csv_workflow_executes_end_to_end(self):
        spec = load_workflow(ROOT / "workflows/csv-filter-render.json")
        out = run_workflow(self.adapter, spec)
        self.assertEqual("EXECUTED", out["status"])
        self.assertEqual(3, out["completed_steps"])
        self.assertEqual("team,status,score\nA,keep,8\nA,keep,10\n", out["outputs"]["render"]["result"]["text"])

    def test_workflow_execution_persists_result_and_hash_chain(self):
        spec = load_workflow(ROOT / "workflows/dependency-order.json")
        with tempfile.TemporaryDirectory() as td:
            out = run_workflow(self.adapter, spec, persist_to=td)
            self.assertEqual("EXECUTED", out["status"])
            self.assertEqual(["ingest", "clean", "analyze", "publish"], out["outputs"]["plan"]["result"]["order"])
            rows = [json.loads(line) for line in (Path(td) / "receipts.jsonl").read_text().splitlines()]
            self.assertEqual(1, len(rows))
            self.assertEqual("0" * 64, rows[0]["previous_receipt_sha256"])
            self.assertEqual(64, len(rows[0]["receipt_sha256"]))
            self.assertTrue((Path(td) / rows[0]["result_file"]).is_file())
            initial = verify(td, rows[0]["receipt_sha256"])
            self.assertEqual(1, initial["executed"])
            with self.assertRaisesRegex(ValueError, "ledger head differs"):
                verify(td, "0" * 64)
            (Path(td) / rows[0]["result_file"]).write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "result digest differs"):
                verify(td)

    def test_preflight_rejects_later_bad_step_before_any_execution(self):
        class RecordingAdapter:
            def __init__(self, inner):
                self.inner = inner
                self.routes = inner.routes
                self.authorized_public_routes = inner.authorized_public_routes
                self.calls = []

            def invoke_by_name(self, *args, **kwargs):
                self.calls.append(args[0])
                return self.inner.invoke_by_name(*args, **kwargs)

        adapter = RecordingAdapter(self.adapter)
        spec = {"id": "preflight", "title": "Reject a late invalid input", "steps": [
            {"id": "first", "route": "math.sha256", "args": {"text": "ok"}},
            {"id": "second", "route": "math.summary", "args": {"values": []}},
        ]}
        out = run_workflow(adapter, spec)
        self.assertEqual("REFUSED", out["status"])
        self.assertFalse(out["attempted"])
        self.assertEqual([], adapter.calls)

    def test_preflight_rejects_forward_reference_and_unauthorized_read(self):
        class RecordingAdapter:
            def __init__(self, inner):
                self.inner = inner
                self.routes = inner.routes
                self.authorized_public_routes = frozenset()
                self.calls = []

            def invoke_by_name(self, *args, **kwargs):
                self.calls.append(args[0])
                return self.inner.invoke_by_name(*args, **kwargs)

        adapter = RecordingAdapter(self.adapter)
        forward = {"id": "forward", "title": "Forward reference", "steps": [
            {"id": "first", "route": "math.sha256", "args": {"text": {"$ref": "later/result/sha256"}}},
            {"id": "later", "route": "math.sha256", "args": {"text": "ok"}},
        ]}
        refused = run_workflow(adapter, forward)
        self.assertEqual("REFUSED", refused["status"])
        self.assertEqual([], adapter.calls)
        unauthorized = {"id": "public", "title": "Denied read", "steps": [
            {"id": "local", "route": "math.sha256", "args": {"text": "ok"}},
            {"id": "remote", "route": "github.repository", "args": {"repo": "python/cpython"}},
        ]}
        refused = run_workflow(adapter, unauthorized)
        self.assertEqual("REFUSED", refused["status"])
        self.assertEqual([], adapter.calls)

    def test_mcp_composes_a_custom_workflow_and_preflights_without_running(self):
        spec = {"id": "custom-summary", "title": "Summarize cumulative values", "steps": [
            {"id": "cumulative", "route": "math.cumulative", "args": {"values": [2, 3, 5]}},
            {"id": "summary", "route": "math.summary", "args": {"values": {"$ref": "cumulative/result/values"}}},
        ]}
        checked = handle({"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "atlas_validate_workflow", "arguments": {"workflow": spec}}})
        preflight = json.loads(checked["result"]["content"][0]["text"])
        self.assertEqual("READY", preflight["status"])
        self.assertFalse(preflight["attempted"])
        self.assertEqual(2, preflight["step_count"])
        result = handle({"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "atlas_compose_workflow", "arguments": {"workflow": spec}}})
        output = json.loads(result["result"]["content"][0]["text"])
        self.assertEqual("EXECUTED", output["status"])
        self.assertEqual(3, output["outputs"]["summary"]["result"]["count"])
        self.assertFalse(result["result"]["isError"])

    def test_mcp_reports_preflight_refusal_as_tool_error(self):
        spec = {"id": "bad-input", "title": "Bad input", "steps": [
            {"id": "bad", "route": "math.summary", "args": {"values": []}},
        ]}
        result = handle({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "atlas_compose_workflow", "arguments": {"workflow": spec}}})
        output = json.loads(result["result"]["content"][0]["text"])
        self.assertEqual("REFUSED", output["status"])
        self.assertTrue(result["result"]["isError"])

    def test_workflow_resume_after_interruption_and_duplicate_replay(self):
        class InterruptingAdapter:
            def __init__(self, inner):
                self.inner = inner
                self.routes = inner.routes
                self.authorized_public_routes = inner.authorized_public_routes
                self.calls = []

            def invoke_by_name(self, *args, **kwargs):
                self.calls.append(args[0])
                if len(self.calls) == 2:
                    raise KeyboardInterrupt()
                return self.inner.invoke_by_name(*args, **kwargs)

        class RecordingAdapter:
            def __init__(self, inner):
                self.inner = inner
                self.routes = inner.routes
                self.authorized_public_routes = inner.authorized_public_routes
                self.calls = []

            def invoke_by_name(self, *args, **kwargs):
                self.calls.append(args[0])
                return self.inner.invoke_by_name(*args, **kwargs)

        spec = {"id": "resume-proof", "title": "Resume after interruption", "steps": [
            {"id": "cumulative", "route": "math.cumulative", "args": {"values": [2, 3, 5]}},
            {"id": "summary", "route": "math.summary", "args": {"values": {"$ref": "cumulative/result/values"}}},
        ]}
        with tempfile.TemporaryDirectory() as td:
            interrupted = InterruptingAdapter(self.adapter)
            with self.assertRaises(KeyboardInterrupt):
                run_workflow(interrupted, spec, persist_to=td, run_id="resume-proof")
            checkpoint = json.loads((Path(td) / "workflow-runs/resume-proof.json").read_text())
            self.assertEqual("RUNNING", checkpoint["status"])
            self.assertEqual(1, len(checkpoint["receipts"]))
            resumed = RecordingAdapter(self.adapter)
            out = run_workflow(resumed, spec, persist_to=td, run_id="resume-proof")
            self.assertEqual("EXECUTED", out["status"])
            self.assertEqual(1, out["resumed_from_step"])
            self.assertEqual(["math.summary"], resumed.calls)
            duplicate = RecordingAdapter(self.adapter)
            replay = run_workflow(duplicate, spec, persist_to=td, run_id="resume-proof")
            self.assertEqual("EXECUTED", replay["status"])
            self.assertTrue(replay["replayed"])
            self.assertFalse(replay["attempted"])
            self.assertEqual([], duplicate.calls)
            self.assertEqual(2, len((Path(td) / "receipts.jsonl").read_text().splitlines()))
            self.assertEqual(2, verify(td)["executed"])

    def test_stable_workflow_id_requires_durable_state(self):
        spec = load_workflow(ROOT / "workflows/dependency-order.json")
        result = run_workflow(self.adapter, spec, run_id="needs-state")
        self.assertEqual("SETUP_REQUIRED", result["status"])
        self.assertFalse(result["attempted"])

    def test_no_unbound_name_or_oversize_json_runs(self):
        self.assertEqual("UNAVAILABLE", self.adapter.invoke_by_name("not.a.route", {})["status"])
        self.assertEqual("REFUSED", self.adapter.invoke_by_name("math.sha256", {"text": "x" * MAX_INPUT_BYTES})["status"])

    def test_lower_capability_intent_routes_to_named_tool_without_running_it(self):
        response = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "atlas_execution_routes", "arguments": {"intent": "calculate mean median and standard deviation"}}})
        result = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual("NEEDS_INPUT", result["status"])
        self.assertEqual("math.summary", result["candidates"][0]["route"])
        self.assertFalse(result["attempted"])
        self.assertFalse(response["result"]["isError"])

    def test_unavailable_intent_returns_no_match_without_execution(self):
        response = handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "atlas_execution_routes", "arguments": {"intent": "deploy my private paid cloud account"}}})
        result = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual("NO_MATCH", result["status"])
        self.assertFalse(result["attempted"])
        self.assertFalse(response["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
