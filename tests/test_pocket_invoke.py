"""Synthetic tests for the Pocket invoke boundary.

These tests create their own tiny Python smoke scripts. They never import,
install, or execute any downloaded Pocket package.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pocket


class InvokeBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="pocket-invoke-test-")
        self.root = Path(self.temp.name)
        self.activated = self.root / "activated"
        self.activated.mkdir()
        self.old_root, self.old_activated = pocket.ROOT, pocket.ACTIVATED
        pocket.ROOT, pocket.ACTIVATED = self.root, self.activated

    def tearDown(self):
        pocket.ROOT, pocket.ACTIVATED = self.old_root, self.old_activated
        self.temp.cleanup()

    def make_item(self, smoke="pass"):
        item = self.activated / "synthetic"
        (item / "venv" / "bin").mkdir(parents=True)
        system_python = next((p for p in (Path("/usr/local/bin/python3"),
                                           Path("/usr/bin/python3"),
                                           Path("/bin/python3")) if p.exists()),
                             Path(sys.executable))
        (item / "venv" / "bin" / "python").symlink_to(system_python)
        (item / "home").mkdir()
        if smoke == "pass":
            body = "import os, socket\n" \
                   "interfaces = [n for _, n in socket.if_nameindex() if n != 'lo']\n" \
                   "probe = os.environ['POCKET_TEST_OUT']\n" \
                   "try:\n" \
                   "    open(os.environ['POCKET_TEST_HOST_SECRET']).read()\n" \
                   "    host = 'visible'\n" \
                   "except OSError:\n" \
                   "    host = 'hidden'\n" \
                   "open(probe, 'w').write('|'.join([host, 'net-isolated' if not interfaces else 'net-visible', 'key-present' if 'OPENAI_API_KEY' in os.environ else 'key-scrubbed']))\n"
        elif smoke == "sleep":
            body = "import time\ntime.sleep(5)\n"
        else:
            body = smoke
        smoke_path = item / "smoke.py"
        smoke_path.write_text(body, encoding="utf-8")
        return {
            "name": "synthetic",
            "python": str(item / "venv" / "bin" / "python"),
            "smoke": str(smoke_path),
            "dir": str(item),
            "home": str(item / "home"),
            "type": "python_venv",
        }

    def test_both_registry_shapes_normalize_to_safe_paths(self):
        act = self.make_item()
        relative_python = Path(act["python"]).relative_to(self.root)
        relative_smoke = Path(act["smoke"]).relative_to(self.root)
        for entrypoint in (
            {"type": "activated_venv", "venv_python": str(relative_python),
             "smoke": str(relative_smoke), "name": "synthetic"},
            {"type": "python_venv", "python": act["python"],
             "smoke": act["smoke"], "package": "synthetic"},
        ):
            normalized = pocket.venv_entrypoint({"entrypoint": json.dumps([entrypoint])})
            self.assertIsNone(normalized.get("broken"))
            self.assertEqual(normalized["dir"], act["dir"])

    def test_outside_paths_and_symlinked_smoke_are_refused(self):
        act = self.make_item()
        outside = self.root / "outside.py"
        outside.write_text("pass\n", encoding="utf-8")
        rec = {"entrypoint": json.dumps([{
            "type": "python_venv", "python": act["python"], "smoke": str(outside)
        }])}
        self.assertIn("outside activated", pocket.venv_entrypoint(rec)["broken"])

        target = self.root / "external-smoke.py"
        target.write_text("pass\n", encoding="utf-8")
        Path(act["smoke"]).unlink()
        Path(act["smoke"]).symlink_to(target)
        rec["entrypoint"] = json.dumps([{
            "type": "python_venv", "python": act["python"], "smoke": act["smoke"]
        }])
        self.assertIn("symlinked", pocket.venv_entrypoint(rec)["broken"])

    def test_non_python_interpreter_and_escaping_home_are_refused(self):
        act = self.make_item()
        interpreter = Path(act["dir"]) / "venv" / "bin" / "python"
        interpreter.unlink()
        interpreter.symlink_to("/bin/sh")
        rec = {"entrypoint": json.dumps([{
            "type": "python_venv", "python": str(interpreter), "smoke": act["smoke"]
        }])}
        self.assertIn("Python executable", pocket.venv_entrypoint(rec)["broken"])

        interpreter.unlink()
        interpreter.symlink_to(sys.executable)
        rec["entrypoint"] = json.dumps([{
            "type": "python_venv", "python": str(interpreter), "smoke": act["smoke"],
            "home": str(self.root / "outside-home")
        }])
        self.assertIn("HOME escapes", pocket.venv_entrypoint(rec)["broken"])

    def test_runner_scrubs_parent_keys_and_hides_host_home_and_network(self):
        if not shutil.which("bwrap"):
            self.skipTest("bubblewrap is unavailable")
        act = self.make_item()
        probe = Path(act["home"]) / "probe.txt"
        host_secret = self.root / "host-secret.txt"
        host_secret.write_text("must-not-be-mounted", encoding="utf-8")
        Path(act["smoke"]).write_text(
            "import os, socket\n"
            "interfaces = [n for _, n in socket.if_nameindex() if n != 'lo']\n"
            f"try: open({str(host_secret)!r}).read(); host = 'visible'\n"
            "except OSError: host = 'hidden'\n"
            "open('/home/pocket/probe.txt', 'w').write('|'.join([host, 'net-isolated' if not interfaces else 'net-visible', 'key-present' if 'OPENAI_API_KEY' in os.environ else 'key-scrubbed']))\n",
            encoding="utf-8",
        )
        old = os.environ.get("OPENAI_API_KEY")
        os.environ["OPENAI_API_KEY"] = "synthetic-parent-secret"
        try:
            result = pocket.run_venv_entrypoint(act, [], 5)
        finally:
            if old is None:
                os.environ.pop("OPENAI_API_KEY", None)
            else:
                os.environ["OPENAI_API_KEY"] = old
        self.assertEqual(result["exit_code"], 0, result)
        self.assertTrue(result["network_isolated"])
        self.assertFalse(result["trading_authorized"])
        self.assertFalse(result["external_actions"])
        self.assertEqual(probe.read_text(encoding="utf-8"), "hidden|net-isolated|key-scrubbed")
        self.assertNotIn("OPENAI_API_KEY", result["env_keys"])
        self.assertIn("entrypoint_sha256", result)
        self.assertNotIn("stdout", result)

    def test_timeout_kills_synthetic_child(self):
        if not shutil.which("bwrap"):
            self.skipTest("bubblewrap is unavailable")
        result = pocket.run_venv_entrypoint(self.make_item("sleep"), [], 0.1)
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["exit_code"], 124)

    def test_output_is_bounded_and_only_digested(self):
        if not shutil.which("bwrap"):
            self.skipTest("bubblewrap is unavailable")
        result = pocket.run_venv_entrypoint(
            self.make_item("import sys\nsys.stdout.write('x' * (5 * 1024 * 1024))\n"), [], 5
        )
        self.assertTrue(result["stdout_truncated"])
        self.assertLessEqual(result["stdout_bytes"], pocket.MAX_CAPTURE_BYTES)
        self.assertIn("stdout_sha256", result)
        self.assertNotIn("stdout", result)

    def test_smoke_arguments_and_invalid_timeouts_fail_closed(self):
        act = self.make_item()
        self.assertEqual(pocket.run_venv_entrypoint(act, ["--live"], 5)["exit_code"], 3)
        self.assertEqual(pocket.run_venv_entrypoint(act, [], 0)["exit_code"], 3)
        self.assertEqual(pocket.run_venv_entrypoint(act, [], float("inf"))["exit_code"], 3)
        script = Path(__file__).resolve().parents[1] / "pocket.py"
        result = subprocess.run([sys.executable, str(script), "invoke", "1", "--run", "--", "--live"],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 3)
        self.assertIn("no caller arguments", result.stdout)

    def test_source_checkout_without_archive_body_explains_restore_step(self):
        script = Path(__file__).resolve().parents[1] / "pocket.py"
        result = subprocess.run([sys.executable, str(script), "counts"],
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 5)
        self.assertIn("restore.py", result.stdout)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
