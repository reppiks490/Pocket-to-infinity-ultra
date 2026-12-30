"""Independent T-012 workflow and receipt tests using real local calculations."""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from orbit.catalog import Catalog, bounded_file
from orbit.flow import Runner, resolve, verify
from ultra.common import Refusal


def fingerprint(x):
    data = json.dumps(x, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def evaluation():
    # Deliberately place the consumer before its producer.
    return {
        "inputs": {"cases": [[8, 0], [4, 6], [0, 9]]},
        "steps": [
            {"id": "rank", "route": "decision.frontier", "args": {
                "directions": ["min", "min"], "values": {"$from": "risk", "path": ["regrets"]}
            }, "checks": [{"path": ["frontier"], "sha256": fingerprint([0, 1, 2])}]},
            {"id": "risk", "route": "decision.regret",
             "args": {"payoffs": {"$input": "cases"}},
             "checks": [{"path": ["value"], "min": 4, "max": 4}]}
        ],
        "return": {"winner": {"$from": "risk", "path": ["optimal", 0]},
                   "efficient": {"$from": "rank", "path": ["frontier"]}}
    }


class OrbitIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def setUp(self):
        self.runner = Runner(self.catalog)
        self.flow = evaluation()
        self.plan = self.runner.plan(self.flow)["plan_sha256"]

    def test_review_does_not_execute_and_consumers_are_ordered(self):
        with patch.object(self.catalog, "execute", side_effect=AssertionError) as called:
            plan = self.runner.plan(self.flow)
            self.assertEqual(plan["executed"], 0)
            self.assertEqual([s["id"] for s in plan["steps"]], ["risk", "rank"])
            with self.assertRaises(Refusal):
                self.runner.run(self.flow, "0"*64, "premature")
            called.assert_not_called()

    def test_receipts_are_consistent_with_independent_calculation(self):
        r = self.runner.run(self.flow, self.plan, "recompute")
        self.assertEqual(r["status"], "EXECUTED")
        expected = {"winner": 1, "efficient": [0, 1, 2]}
        self.assertEqual(r["result"], expected)
        self.assertEqual(r["result_sha256"], fingerprint(expected))
        losses = [[0, 9], [4, 3], [8, 0]]
        first, second = r["steps"]
        self.assertEqual(first["input_sha256"], fingerprint({"payoffs": self.flow["inputs"]["cases"]}))
        self.assertEqual(first["result_sha256"], fingerprint(
            dict(regrets=losses, optimal=[1], worst=[9, 4, 8], value=4)))
        self.assertEqual(second["input_sha256"], fingerprint(dict(directions=["min", "min"], values=losses)))
        self.assertEqual(second["result_sha256"], fingerprint(
            dict(layers=[[0, 1, 2]], frontier=[0, 1, 2], witness=[None]*3)))

    def test_modified_inputs_assertions_or_projection_require_new_review(self):
        self.runner.run(self.flow, self.plan, "already-used")
        data, checks, projection = [deepcopy(self.flow) for _ in range(3)]
        data["inputs"]["cases"][0][0] = 7
        checks["steps"][1]["checks"][0]["min"] = 0
        projection["return"]["winner"]["path"] = ["value"]
        for flow in [data, checks, projection]:
            other = self.runner.plan(flow)["plan_sha256"]
            self.assertNotEqual(other, self.plan)
            with self.assertRaises(Refusal):
                self.runner.run(flow, self.plan, "unreviewed")
            with self.assertRaises(Refusal):
                self.runner.run(flow, other, "already-used")

    def test_replay_is_immutable_and_scoped(self):
        result = self.runner.run(self.flow, self.plan, "repeat")
        result["result"]["efficient"].clear()
        with patch.object(self.catalog, "execute", side_effect=AssertionError) as execute:
            cached = self.runner.run(self.flow, self.plan, "repeat")
            execute.assert_not_called()
        self.assertTrue(cached["replayed"])
        self.assertEqual(cached["result"]["efficient"], [0, 1, 2])
        self.assertEqual(fingerprint(cached["result"]), cached["result_sha256"])
        with self.assertRaises(Refusal):
            Runner(self.catalog).run(self.flow, self.plan, "repeat", resume=True)

    def test_manual_resume_only_reuses_verified_results(self):
        original = self.catalog.execute
        calls = []

        def interrupt(name, args):
            calls.append(name)
            if len(calls) == 2:
                raise KeyboardInterrupt()
            return original(name, args)

        with patch.object(self.catalog, "execute", side_effect=interrupt):
            first = self.runner.run(self.flow, self.plan, "interrupt")
            self.assertEqual(first["status"], "INTERRUPTED")
            self.assertEqual(first["verified_prefix"], 1)
            self.assertNotIn("result", first)
            with self.assertRaises(Refusal):
                self.runner.run(self.flow, self.plan, "interrupt")
            second = self.runner.run(self.flow, self.plan, "interrupt", resume=True)
        self.assertEqual(calls, ["decision.regret", "decision.frontier", "decision.frontier"])
        self.assertEqual(second["status"], "EXECUTED")
        self.assertEqual(second["reused_steps"], 1)
        fresh = Runner(self.catalog).run(self.flow, self.plan, "clean")
        self.assertEqual(second["result_sha256"], fresh["result_sha256"])
        self.assertEqual(second["steps"], fresh["steps"])

    def test_refuse_wrong_result_and_detect_changed_prefix(self):
        wrong = deepcopy(self.flow)
        wrong["steps"][0]["checks"][0]["sha256"] = fingerprint([1])
        plan = self.runner.plan(wrong)["plan_sha256"]
        refused = self.runner.run(wrong, plan, "wrong")
        self.assertEqual(refused["status"], "STEP_REFUSED")
        self.assertNotIn("result", refused)
        self.assertEqual([s["id"] for s in refused["steps"]], ["risk"])
        # Simulate accidental corruption in the in-memory cache.
        record = self.runner.cache["wrong"]
        checkpoint = json.loads(record["payload"])
        checkpoint["results"]["risk"]["regrets"][0][0] = 13
        record["payload"] = json.dumps(checkpoint).encode()
        with self.assertRaises(Refusal):
            self.runner.run(wrong, plan, "wrong", resume=True)

    def test_projection_bounds_and_literal_data(self):
        large = "a"*300_000
        ref = {"$input": "data"}
        with self.assertRaises(Refusal):
            resolve([ref, ref], {"data": large}, {})
        # Neither literal text nor an input value is evaluated as another reference.
        reserved = {"$from": "nonexistent", "path": ["x"]}
        self.assertEqual(resolve({"$literal": reserved}, {}, {}), reserved)
        self.assertEqual(resolve(ref, {"data": reserved}, {}), reserved)
        with self.assertRaises(Refusal):
            verify({"flag": True}, [{"path": ["flag"], "equals": 1}])

    def test_workflow_contract_refuses_cycles_and_invalid_paths(self):
        for invalid in [
            {"$from": "risk", "path": ["no_such_output"]},
            {"$from": "risk", "path": ["value"]},  # integer cannot feed an array
            {"$from": "rank", "path": ["layers"]},
            {"$from": "risk", "path": ["regrets", True]},
            {"$from": "risk", "path": ["regrets", -1]},
            {"$from": "risk", "path": ["regrets"], "extra": True},
        ]:
            changed = deepcopy(self.flow)
            changed["steps"][0]["args"]["values"] = invalid
            with self.assertRaises(Refusal):
                self.runner.plan(changed)

    def test_independent_checked_branch_blocks_release(self):
        # The guard depends on risk but neither contributes directly to the return.
        step = {"id": "seats", "route": "decision.rations",
                "args": {"demands": [1, 3], "weights": [2, 1], "supply": 3}}
        self.flow["steps"].append(step)
        self.flow["return"] = {"shares": {"$from": "seats", "path": ["shares"]}}
        del self.flow["steps"][1]["checks"]
        plan = self.runner.plan(self.flow)
        good = self.runner.run(self.flow, plan["plan_sha256"], "guard")
        self.assertEqual(good["result"], {"shares": [1, 2]})
        self.flow["steps"][0]["checks"][0]["sha256"] = fingerprint([0, 1])
        plan = self.runner.plan(self.flow)
        failed = self.runner.run(self.flow, plan["plan_sha256"], "guard-fail")
        self.assertEqual(failed["status"], "STEP_REFUSED")
        self.assertEqual(failed["failed_step"], "rank")
        self.assertNotIn("result", failed)

    def test_changed_source_rejected_before_dispatch(self):
        # Leave checkout files untouched and simulate a one-byte change as read.
        def drifted_read(path, limit):
            body = bounded_file(path, limit)
            return body + b" " if path.name == "native_html.py" else body

        with patch("orbit.catalog.bounded_file", side_effect=drifted_read):
            with patch.object(self.catalog, "execute", side_effect=AssertionError) as execute:
                with self.assertRaises(Refusal):
                    self.runner.run(self.flow, self.plan, "drift")
                execute.assert_not_called()

    def test_descriptions_are_detached_from_reviewed_contracts(self):
        route = "decision.regret"
        snapshot = self.catalog.describe(route)
        original = deepcopy(snapshot)
        snapshot["input_schema"]["required"].clear()
        snapshot["example"]["payoffs"][0][0] += 1
        snapshot["outputs"].clear()
        self.assertEqual(self.catalog.describe(route), original)

    def test_decision_chart_output(self):
        if not self.catalog.entries["pocket_native_plot_parallel"]["available"]:
            self.skipTest("requires trusted Node runtime")
        flow = json.loads((ROOT/"examples/orbit-decision.json").read_bytes())
        plan = self.runner.plan(flow)
        r = self.runner.run(flow, plan["plan_sha256"], "chart")
        self.assertEqual(r["status"], "EXECUTED")
        self.assertEqual(sum(s["checks"] for s in r["steps"]), 8)
        result = r["result"]
        self.assertEqual(result["robust_options"], [1])
        self.assertEqual(result["signal_choices"], [[0], [2]])
        self.assertEqual(result["perfect_gain"], 4)
        svg = base64.b64decode(result["chart"]["base64"], validate=True)
        self.assertEqual(hashlib.sha256(svg).hexdigest(), result["chart_sha256"])
        tree = ElementTree.fromstring(svg)
        self.assertEqual(tree.tag, "{http://www.w3.org/2000/svg}svg")
        words = " ".join(tree.itertext())
        for label in ["Garden", "Courtyard", "Hall", "Annex", "Dry", "Rain"]:
            self.assertIn(label, words)


if __name__ == "__main__":
    unittest.main()
