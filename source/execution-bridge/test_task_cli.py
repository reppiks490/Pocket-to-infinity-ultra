"""Exercise the local CLI from an unrelated directory with isolated Python."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class TaskCLITests(unittest.TestCase):
    def invoke(self, payload, *args):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload).encode()
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(__file__).resolve().with_name("task_cli.py")
            proc = subprocess.run([sys.executable, "-I", "-B", str(script), *args], cwd=tmp,
                                  input=payload, capture_output=True, timeout=10)
            self.assertFalse(list(Path(tmp).iterdir()))
            return proc

    def test_explicit_execution_required(self):
        req = {"goal": "Analyze measurements", "inputs": {"values": [5, 8, 11]},
               "execute_authorized": True}
        plan = self.invoke(req)
        self.assertEqual(plan.returncode, 0, plan.stderr)
        self.assertEqual(json.loads(plan.stdout)["status"], "TASK_PLANNED")
        self.assertFalse(json.loads(plan.stdout)["attempted"])
        actual = self.invoke(req, "--execute")
        self.assertEqual(actual.returncode, 0, actual.stderr)
        result = json.loads(actual.stdout)
        self.assertEqual(result["status"], "TASK_EXECUTED")
        self.assertEqual(result["receipts"][0]["result"]["mean"], 8)

    def test_goal_and_emission(self):
        for goal, inputs, key, expected in (
            ("Prepare document", {"text": "Café"}, "draft", "Café"),
            ("Deduplicate and export CSV", {"csv": "n\n3\n3\n"}, "csv", "n\n3\n"),
            ("Verify patch", {"source": ["a"], "diff": ["@@ -1 +1 @@", "-a", "+b"],
                              "expected": ["b"]}, "patched_lines", "b\n"),
        ):
            with self.subTest(key=key):
                proc = self.invoke(inputs, "--goal", goal, "--execute", "--emit", key)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(proc.stdout, expected.encode())

    def test_goal_to_runnable_app(self):
        proc = self.invoke(b"", "--goal", "Build a task tracker", "--execute", "--emit", "html")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.startswith(b"<!doctype html>"))
        self.assertIn(b'"tracker":true', proc.stdout)

    def test_permissions_cannot_be_widened(self):
        for req, gate in (
            ({"goal": "Research papers", "inputs": {"query": "solar"},
              "permissions": {"allow_public_reads": True}}, "allow_public_reads"),
            ({"goal": "Summarize values", "inputs": {"values": [1]},
              "execute_authorized": False}, "execute_authorized"),
            ({"goal": "Summarize values", "inputs": {"values": [1]},
              "permissions": {"allow_local_compute": False}}, "allow_local_compute"),
        ):
            proc = self.invoke(req, "--execute")
            self.assertNotEqual(proc.returncode, 0)
            result = json.loads(proc.stdout)
            self.assertFalse(result["attempted"])
            self.assertIn(gate, result["permission_gates"])

    def test_no_artifact_for_partial_missing_or_plan(self):
        task = {"goal": "Analyze values", "inputs": {"values": [1, 2]}}
        mismatch = {"step": "summary", "path": "/mean", "equals": 10}
        bad = {**task, "inputs": {**task["inputs"], "checks": [mismatch]}}
        for req, flags in ((bad, ("--execute", "--emit", "draft")),
                           (task, ("--execute", "--emit", "csv")),
                           (task, ("--emit", "draft"))):
            proc = self.invoke(req, *flags)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, b"")

    def test_malformed_or_sensitive_input_is_never_echoed(self):
        for payload in (b'{"goal":"sentinel","goal":"again"}', b"sentinel" * 40000,
                        {"goal": "Prepare document", "inputs": {"text": "token=sentinel"}},
                        {"goal": "Analyze", "inputs": {"$ref": "sentinel"}}):
            proc = self.invoke(payload, "--execute")
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn(b"sentinel", proc.stdout + proc.stderr)
            self.assertNotIn(b"Traceback", proc.stderr)
