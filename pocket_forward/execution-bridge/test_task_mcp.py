"""The public task entry point must preserve the existing MCP execution gate."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

import mcp_stdio


class TaskMCPTests(unittest.TestCase):
    def test_task_execution_preserves_redacted_journals(self):
        from evidence_manifest import verify_manifest
        from receipt_journal import Journal
        for server, option in (("mcp_stdio.py", "--receipt-log"), ("evidence_stdio.py", "--evidence-log")):
            with self.subTest(server=server), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"ledger"
                request = {"goal": "Prepare document", "inputs": {"text": "Test-only memo contents"},
                           "execute_authorized": True}
                batch = [{"jsonrpc": "2.0", "method": "tools/call", "id": i,
                          "params": {"name": "pocket_task", "arguments": {"mode": mode, "request": request}}}
                         for i, mode in enumerate(("plan", "execute"))]
                proc = subprocess.run([sys.executable, "-B", server, option, str(path)],
                                      input="".join(json.dumps(x) + "\n" for x in batch),
                                      cwd=Path(__file__).parent, text=True, capture_output=True,
                                      timeout=10, check=True)
                out = json.loads(json.loads(proc.stdout.splitlines()[1])["result"]["content"][0]["text"])
                self.assertEqual(out["status"], "TASK_EXECUTED")
                if option == "--receipt-log":
                    entries, _ = Journal(path).read(out["journal_head_sha256"])
                else:
                    data = json.loads(path.read_text())
                    self.assertEqual(verify_manifest(data, out["evidence_head_sha256"])["count"], 1)
                    entries = data["entries"]
                self.assertEqual(len(entries), 1)
                self.assertEqual(entries[0]["receipt"]["request_id"], out["request_id"])
                self.assertEqual(entries[0]["receipt"]["input_sha256"], out["workflow_sha256"])
                self.assertNotIn("Test-only memo contents", path.read_text())

    def call(self, name, arguments):
        result = mcp_stdio.reply({"jsonrpc": "2.0", "id": 8,
                                  "method": "tools/call",
                                  "params": {"name": name, "arguments": arguments}})
        self.assertNotIn("error", result)
        return json.loads(result["result"]["content"][0]["text"])

    def test_task_tool_is_listed_and_runs_authorized_local_analysis(self):
        listed = mcp_stdio.reply({"jsonrpc": "2.0", "id": 7, "method": "tools/list"})
        self.assertIn("pocket_task", [tool["name"] for tool in listed["result"]["tools"]])
        request = {"goal": "Analyze these measurements and report mean and spread",
                   "inputs": {"values": [3, 4, 8]},
                   "permissions": {"allow_local_compute": True}}
        plan = self.call("pocket_task", {"request": request, "mode": "plan"})
        self.assertEqual(plan["status"], "TASK_PLANNED")
        self.assertFalse(plan["attempted"])
        executed = self.call("pocket_task", {"request": {**request, "execute_authorized": True},
                                             "mode": "execute"})
        self.assertEqual(executed["status"], "TASK_EXECUTED")
        self.assertTrue(executed["attempted"])
        self.assertIn("math.summary", [r["route"] for r in executed["receipts"]])

    def test_task_execute_requires_explicit_authorization(self):
        result = self.call("pocket_task", {"request": {"goal": "Summarize values",
                        "inputs": {"values": [2, 5, 9]}}, "mode": "execute"})
        self.assertFalse(result["attempted"])
        self.assertEqual(result["status"], "TASK_BLOCKED")


if __name__ == "__main__":
    unittest.main()
