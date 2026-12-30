"""Exercise Pocket Solve as an ordinary user and an independent stdio client."""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, "-I", "-B", str(ROOT / "solve.py")]
TABLE = {"csv": "Team,Hours\nField,0.1\nStudio,1.9\nField,0.2", "group": "Team", "value": "Hours"}
TASK = {"goal": "Report grouped totals", "inputs": TABLE}
ROUTE = {"route": "table.totals", "args": TABLE}


def frame(method, rid=None, **params):
    message = {"jsonrpc": "2.0", "method": method, "params": params}
    if rid is not None:
        message["id"] = rid
    return json.dumps(message).encode() + b"\n"


def invoke(rid, args, name="pocket_solve"):
    return frame("tools/call", rid, name=name, arguments=args)


HELLO = (frame("initialize", 0, protocolVersion="2025-06-18", capabilities={},
               clientInfo={"name": "test", "version": "1"}) + frame("notifications/initialized"))


class SolveTransport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = Path(folder.name)

    def command(self, *args, data=b"", code=0):
        payload = data if isinstance(data, bytes) else json.dumps(data).encode()
        completed = subprocess.run(
            [*CLI, *args], input=payload, capture_output=True, timeout=15, cwd=self.cwd,
            env={"LANG": "C.UTF-8", "PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(self.cwd)})
        self.assertEqual(completed.stderr, b"")
        self.assertEqual(completed.returncode, code, completed.stdout[:256])
        if args == ("serve",):
            return [json.loads(raw) for raw in completed.stdout.splitlines()]
        return json.loads(completed.stdout)

    def rpc(self, data):
        replies = self.command("serve", data=HELLO + data)
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        return {r["id"]: r for r in replies[1:]}

    def read_tool(self, reply, fails=False):
        result = reply["result"]
        self.assertIs(result["isError"], fails)
        self.assertEqual(len(result["content"]), 1)
        self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
        return result["structuredContent"]

    def test_cli_routes_and_decimal_execution(self):
        rows = self.command("routes", "table.totals")["routes"]
        self.assertEqual(len(rows), 1)
        self.assertIn("csv", rows[0]["example"])
        check = self.command("execute", "table.totals", data=TABLE)
        self.assertFalse(check["attempted"])
        self.assertNotIn("result", check)
        done = self.command("execute", "table.totals", "--run", data=TABLE)
        self.assertEqual(done["input_sha256"], check["input_sha256"])
        self.assertEqual(done["result"]["total"], "2.2")
        self.assertEqual(done["result"]["groups"][0]["total"], "0.3")
        self.assertFalse(done["trading_authorized"])
        self.assertFalse(self.command("execute", "external.missing", "--run", data={}, code=3)["attempted"])

    def test_cli_requires_run_and_honors_explicit_denial(self):
        self.assertIn("totals", self.command("examples")["examples"])
        self.assertIn("inputs", self.command("examples", "totals"))
        plan = self.command("task", data=dict(TASK, execute_authorized=True))
        self.assertEqual(plan["status"], "TASK_PLANNED")
        declined = self.command("task", "--run", data=dict(TASK, execute_authorized=False), code=3)
        self.assertEqual(declined["status"], "TASK_BLOCKED")
        self.assertFalse(declined["attempted"])
        self.command("task", "--r", data=TASK, code=2)  # No abbreviation for --run.
        self.command("task", "--bundle", "draft.zip", data=TASK, code=3)
        self.assertFalse((self.cwd / "draft.zip").exists())

    def test_cli_create_verify_refuse_overwrite(self):
        dest = self.cwd / "report.zip"
        args = ("task", "--example", "totals", "--run", "--bundle", str(dest))
        result = self.command(*args)
        self.assertEqual(result["status"], "TASK_EXECUTED")
        original = dest.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        self.assertEqual(result["bundle"]["sha256"], digest)
        self.assertEqual(self.command("verify", str(dest))["sha256"], digest)
        self.command(*args, code=3)
        self.assertEqual(dest.read_bytes(), original)
        bad = self.cwd / "truncated.zip"
        bad.write_bytes(original[:-3])
        self.assertEqual(self.command("verify", str(bad), code=3)["status"], "INVALID")

    def test_cli_refuses_malformed_data_without_echoing(self):
        for data, code in [(b'{"csv":"hidden-marker","csv":2}', 3),
                           (b'{"csv": NaN}', 3), (b'{"csv":"\xff"}', 2),
                           (b"[" * 3000, 2), (b"x" * 66000, 3)]:
            out = self.command("execute", "table.totals", "--run", data=data, code=code)
            self.assertNotIn("hidden-marker", str(out))
            self.assertNotIn("result", out)

    def test_mcp_discovery_and_task_handoff(self):
        lookup = "pocket_solve_routes"
        r = self.rpc(frame("tools/list", 1) + invoke(2, {"query": "table.totals"}, lookup)
                     + invoke(3, {"example": "totals"}, lookup))
        tools = r[1]["result"]["tools"]
        self.assertEqual({t["name"] for t in tools}, {lookup, "pocket_solve", "pocket_solve_execute"})
        self.assertTrue(all(t["annotations"]["openWorldHint"] is False for t in tools))
        self.assertEqual(self.read_tool(r[2])["count"], 1)
        request = self.read_tool(r[3])["request"]
        self.assertEqual(request, self.command("examples", "totals"))
        plan = self.read_tool(self.rpc(invoke(4, request))[4])
        self.assertEqual(plan["status"], "TASK_PLANNED")
        self.assertNotIn("bundle", plan)
        bound = dict(request, execute_authorized=True, return_bundle=True,
                     reviewed_workflow_sha256=plan["workflow_sha256"])
        changed = dict(bound, inputs=TABLE)
        executed = self.rpc(invoke(5, bound) + invoke(6, changed))
        result = self.read_tool(executed[5])
        self.assertEqual(result["status"], "TASK_EXECUTED")
        package = result["bundle"]
        blob = base64.b64decode(package["base64"], validate=True)
        self.assertEqual(hashlib.sha256(blob).hexdigest(), package["sha256"])
        self.assertEqual(len(blob), package["bytes"])
        with ZipFile(io.BytesIO(blob)) as archive:
            self.assertIn("report.html", archive.namelist())
            self.assertEqual(json.loads(archive.read("receipt.json"))["workflow_sha256"], plan["workflow_sha256"])
        self.assertEqual(self.read_tool(executed[6], True)["status"], "TASK_BLOCKED")
        self.assertEqual(list(self.cwd.iterdir()), [])  # No server-side artifacts.

    def test_mcp_permission_and_transport_guards(self):
        route = "pocket_solve_execute"
        r = self.rpc(invoke(1, ROUTE, route)
                     + invoke(2, dict(ROUTE, execute_authorized=True), route)
                     + invoke(3, dict(ROUTE, execute_authorized="true"), route)
                     + invoke(4, dict(TASK, return_bundle=True))
                     + invoke(5, dict(TASK, output_path="forbidden.zip", execute_authorized=True))
                     + invoke(6, dict(TASK, inputs={"password": "hidden-marker"}))
                     + invoke(7, dict(TASK, inputs={"$ref": "file:///not-allowed"})))
        self.assertEqual(self.read_tool(r[1])["status"], "READY_TO_TEST")
        self.assertEqual(self.read_tool(r[2])["result"]["total"], "2.2")
        for key in range(3, 8):
            self.assertEqual(self.read_tool(r[key], True)["status"], "REFUSED")
        self.assertNotIn("hidden-marker", str(r))
        self.assertFalse((self.cwd / "forbidden.zip").exists())

    def test_mcp_duplicate_and_notification_do_not_run_twice(self):
        call = invoke("duplicate", dict(ROUTE, execute_authorized=True), "pocket_solve_execute")
        rows = self.command("serve", data=HELLO + call + call + invoke(None, TASK))
        self.assertEqual(len(rows), 3)
        responses = [r for r in rows if r["id"] == "duplicate"]
        ok, = [r for r in responses if "result" in r]
        bad, = [r for r in responses if "error" in r]
        self.assertEqual(self.read_tool(ok)["result"]["total"], "2.2")
        self.assertEqual(bad["error"]["code"], -32600)

    def test_mcp_protocol_errors_recover(self):
        bad = (b'{"id":2,"id":3}\n' + b" " * 200000 + b"\n" + b'"\xff"\n')
        frames = (frame("tools/list", 1) + bad + HELLO + frame("unknown", 2)
                  + invoke(3, {}, "unlisted") + frame("ping", 4))
        rows = self.command("serve", data=frames)
        self.assertEqual([r["error"]["code"] for r in rows if "error" in r],
                         [-32002, -32700, -32700, -32700, -32601, -32602])
        self.assertEqual(rows[-1]["result"], {})

    def test_mcp_bounded_queue_and_cancellation(self):
        # Hold the only worker until cancellation has been acknowledged. No timing assumptions.
        sys.path.insert(0, str(ROOT))
        try:
            from ultra.task_mcp import MAX_PENDING, Session
        finally:
            sys.path.pop(0)
        gate = Event()
        replies = []
        with ThreadPoolExecutor(max_workers=1) as worker:
            worker.submit(gate.wait, 10)
            session = Session(worker)
            session.write = replies.append
            try:
                for line in HELLO.splitlines():
                    session.accept(json.loads(line))
                for rid in range(1, MAX_PENDING + 1):
                    accepted = session.accept(json.loads(invoke(rid, dict(TASK, execute_authorized=True))))
                    self.assertIsNone(accepted)
                full = session.accept(json.loads(invoke("full", TASK)))
                self.assertEqual(full["error"]["code"], -32000)
                for rid in range(1, MAX_PENDING + 1):
                    cancel = frame("notifications/cancelled", requestId=rid)
                    self.assertIsNone(session.accept(json.loads(cancel)))
            finally:
                gate.set()
        self.assertFalse(session.pending)
        self.assertEqual(len(replies), MAX_PENDING)
        for reply in replies:
            self.assertEqual(self.read_tool(reply, True)["status"], "CANCELLED")


if __name__ == "__main__":
    unittest.main()
