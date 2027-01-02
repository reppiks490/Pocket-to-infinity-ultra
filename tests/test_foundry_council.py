"""Test model boundaries using a synthetic loopback provider substitute, no downloads."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket_foundry.engine import Engine
from pocket_foundry.catalog import Catalog
from pocket_foundry.council import models


class Planners(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def setUp(self):
        self.e = Engine(":memory:", self.catalog)
        self.addCleanup(self.e.close)
        self.request = {"action": "council", "model": "sample:local", "goal": "Chart sales."}
        self.installed = {"models": [{"name": "sample:local", "size": 20},
                                     {"name": "sample:cloud", "size": 20},
                                     {"name": "remote", "remote_host": "not-local", "size": 1}]}

    @patch("pocket_foundry.council.local_request")
    def test_proposal_only(self, fake):
        fake.return_value = self.installed
        self.assertEqual(models(), ["sample:local"])
        fake.side_effect = [
            self.installed, {},
            {"response": json.dumps({"tools": ["sales.dashboard"], "reason": "Sales"})},
            {"response": json.dumps({"tools": ["sales.dashboard", "sales.dashboard"], "reason": "Compare"})},
            {"response": json.dumps({"choice": 0, "reason": "Scope"})}]
        reply = self.e.dispatch(self.request)
        self.assertFalse(reply["executed"])
        self.assertEqual(reply["request"]["steps"][0]["tool"], "sales.dashboard")
        self.assertEqual(self.e.store.history(), [])
        self.assertEqual(self.e.execute(reply["request"])["result"]["total"], 480)

    @patch("pocket_foundry.council.local_request")
    def test_retrieval_and_checked_sales_workflow(self, fake):
        self.request["goal"] = "Build a sortable sales dashboard from a CSV table and check totals."
        answer = {"response": json.dumps({"tools": ["verify.equal"], "reason": "Check"})}
        fake.side_effect = [self.installed, {}, answer, answer,
                            {"response": json.dumps({"choice": 1, "reason": "Check"})}]
        plan = self.e.dispatch(self.request)["request"]
        self.assertNotIn("studio.captions", fake.call_args_list[2].args[1]["prompt"])
        self.assertEqual([s["tool"] for s in plan["steps"]], ["sales.dashboard", "verify.equal"])
        self.assertTrue(self.e.execute(plan)["result"]["passed"])
        plan["inputs"]["expected"] = 479
        with self.assertRaisesRegex(ValueError, "Acceptance check failed"):
            self.e.execute(plan)

    @patch("pocket_foundry.council.local_request")
    def test_sales_check_stays_last_with_extra_suggestions(self, fake):
        self.request["goal"] = "Check sales dashboard with captions, storyboard, quiz and orbit."
        ids = ["studio.captions", "studio.storyboard", "studio.quiz", "studio.orbit"]
        answer = {"response": json.dumps({"tools": ids, "reason": "Media"})}
        fake.side_effect = [self.installed, {}, answer, answer,
                            {"response": json.dumps({"choice": 0, "reason": "Media"})}]
        result = self.e.dispatch(self.request)
        plan = result["request"]
        self.assertEqual([s["tool"] for s in plan["steps"]], ["sales.dashboard", *ids[:2], "verify.equal"])
        self.assertEqual(result["proposals"][0]["tools"], [s["tool"] for s in plan["steps"]])
        self.assertEqual(self.e.execute(plan)["result"]["verified"], 480)

    @patch("pocket_foundry.council.local_request")
    def test_no_remote_or_arbitrary_code(self, fake):
        fake.side_effect = [self.installed, {"remote_host": "remote"}]
        with self.assertRaises(ValueError):
            self.e.dispatch(self.request)
        fake.side_effect = [self.installed, {}, {"response": json.dumps({"tools": ["shell"], "reason": "-"})}]
        with self.assertRaises(ValueError):
            self.e.dispatch(self.request)
        self.assertEqual(self.e.store.history(), [])

    def test_feedback_and_recall(self):
        self.e.store.note("Tickets", "venue")
        receipt = self.e.execute({"tool": "business.capacity", "args": {"capacity": 429, "booked": 11}})
        recalled = self.e.dispatch({"action": "recall", "query": "429"})
        self.assertEqual(recalled["runs"][0]["id"], receipt["id"])
        self.e.dispatch({"action": "rate", "id": receipt["id"], "verdict": "useful"})
        self.assertEqual(self.e.dispatch({"action": "discover", "query": "business"})[0]["id"], "business.capacity")
        self.assertEqual(self.e.dispatch({"action": "discover", "query": "xyzzynotintools"}), [])


if __name__ == "__main__":
    unittest.main()
