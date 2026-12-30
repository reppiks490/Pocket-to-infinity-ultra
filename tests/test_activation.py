"""No registry, network or downloaded programs needed. Fixtures are local."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ultra import activation as runner


def _can_use_seccomp():
    if sys.platform != "linux":
        return False
    try:
        import ctypes
        ctypes.CDLL("libseccomp.so.2")
        return True
    except (ImportError, OSError):
        return False


guarded = unittest.skipUnless(_can_use_seccomp(), "requires Linux libseccomp.so.2")


class ActivationTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(area.cleanup)
        self.root = Path(area.name) / "activated"
        self.folder = self.root / "demo"
        self.python = self.folder / "venv/bin/python"
        self.python.parent.mkdir(parents=True)
        self.python.symlink_to(sys.executable)
        (self.folder / "venv/pyvenv.cfg").write_text(
            f"home = {Path(sys.executable).parent}\ninclude-system-site-packages = false\n")
        self.script = self.folder / "smoke.py"
        self.script.write_text("print('checked')\n")
        self.lock = self.folder / "requirements.lock.txt"
        self.lock.write_text("# nothing installed\n")
        self.entry = dict(type="python_venv", package="demo", python=str(self.python),
                          wave="ULTRA-U1", smoke=str(self.script), lockfile=str(self.lock))

    def record(self, **attrs):
        return dict({"idx": 20, "name": "demo", "invoke_status": "invocable_now",
                     "entrypoint": json.dumps(self.entry)}, **attrs)

    def select(self, **attrs):
        return runner.venv_entrypoint(self.record(**attrs), self.root)

    def smoke(self, text, args=(), timeout=6):
        self.script.write_text(text)
        act = self.select()
        self.assertNotIn("broken", act)
        return runner.run_venv_entrypoint(act, args, timeout)

    def test_both_registry_shapes_and_relative_paths(self):
        self.assertEqual(self.select()["smoke_sha256"], hashlib.sha256(self.script.read_bytes()).hexdigest())
        wave1 = dict(type="activated_venv", name="demo", venv_python="activated/demo/venv/bin/python",
                     script="activated/demo/smoke.py", home="activated/demo/home")
        act = self.select(invoke_status="invocable_now_activated_venv", entrypoint=json.dumps([wave1]))
        self.assertEqual(act["python"], str(self.python))
        self.assertEqual(act["home"], str(self.folder / "home"))

    def test_only_reviewed_statuses(self):
        for status in ("quarantined", "invocable_now_pending", "invocable_now_muse_native_or_connected",
                       "public_api_no_key", "blocked", "", None):
            self.assertIsNone(self.select(invoke_status=status))
        for args in (dict(idx=7879), dict(idx="7887"), dict(blocker="HARD BLOCK"),
                     dict(name="prohibited/mlfinlab"), dict(name="evilginx2")):
            self.assertIsNone(self.select(**args))
        self.entry["wave"] = "ULTRA-U2"
        self.assertIn("broken", self.select())

    def test_malformed_and_ambiguous(self):
        self.assertIsNone(self.select(entrypoint="null"))
        self.assertIn("broken", self.select(entrypoint=json.dumps([self.entry, self.entry])))
        self.assertIn("broken", self.select(entrypoint=json.dumps(dict(self.entry, python=6))))
        self.assertIn("broken", self.select(entrypoint="{"))
        self.assertEqual(runner.run_venv_entrypoint(dict(self.select()), [], 2)["exit_code"], 4)

    def test_bad_paths_and_pins(self):
        for changes in [
            {"home": str(self.root.parent)}, {"python": sys.executable},
            {"smoke": "activated/../bad.py"}, {"smoke": "activated/different/smoke.py"},
            {"smoke_sha256": "0"*64}, {"lockfile_sha256": "0"*64},
            {"python": "demo/venv/bin/sh"}, {"lockfile": "demo/venv/pyvenv.cfg"}]:
            self.assertIn("broken", self.select(entrypoint=json.dumps(dict(self.entry, **changes))))

    def test_symlinked_artifact_or_parent(self):
        for path in [self.script, self.lock, self.python.parent.parent / "pyvenv.cfg",
                     self.python.parent, self.python.parent.parent, self.folder, self.root]:
            with self.subTest(component=path.name):
                elsewhere = self.root.parent / "other"
                path.rename(elsewhere)
                path.symlink_to(elsewhere)
                self.assertIn("broken", self.select())
                path.unlink()
                elsewhere.rename(path)

    def test_interpreter_escape(self):
        self.python.unlink()
        outside = self.root.parent / "python"
        outside.write_text("not an interpreter")
        outside.chmod(0o700)
        self.python.symlink_to(outside)
        self.assertIn("broken", self.select())
        self.python.unlink()
        self.python.write_text("not an interpreter")
        self.python.chmod(0o700)
        self.assertIn("broken", self.select())

    def test_home_and_tmp_escape(self):
        for name in ("home", "tmp"):
            symlink = self.folder / name
            symlink.symlink_to(self.root.parent)
            self.assertIn("broken", self.select())
            symlink.unlink()

    def test_stale_entry(self):
        act = self.select()
        self.script.write_text("raise AssertionError\n")
        with patch.object(runner.subprocess, "Popen") as process:
            result = runner.run_venv_entrypoint(act, [], 3)
            process.assert_not_called()
            self.assertEqual(result["exit_code"], 4)
            self.assertFalse(result["attempted"])

    def test_invalid_controls(self):
        with patch.object(runner.subprocess, "Popen") as process:
            for timeout in [float("nan"), float("inf"), 3601, -2, 0, True, "4"]:
                self.assertEqual(runner.run_venv_entrypoint(self.select(), [], timeout)["exit_code"], 3)
            for args in [None, ["abc"]*65, ["x\0y"], ["a"*1025], ["--password"], ["--api-key"],
                         ["--live-trading"], ["--order"], ["--token"]]:
                self.assertEqual(runner.run_venv_entrypoint(self.select(), args, 4)["exit_code"], 3)
            process.assert_not_called()

    @guarded
    def test_socket_restriction_and_scrubbed_environment(self):
        smoke = """
import json, os, socket, sys
assert sys.flags.isolated and sys.dont_write_bytecode
assert sys.stdin.read() == ''
assert os.environ['HOME'] != os.environ['TMPDIR']
assert os.path.isdir(os.environ['HOME']) and os.path.isdir(os.environ['TMPDIR'])
assert 'CLI_SENTINEL' not in os.environ and 'HTTP_PROXY' not in os.environ
assert sys.argv[1:] == ['--mode', 'example']
try:
    socket.socket()
except PermissionError:
    print('offline')
else:
    raise AssertionError('socket allowed')
"""
        with patch.dict(os.environ, {"CLI_SENTINEL":"absent","HTTP_PROXY":"absent"}):
            result = self.smoke(smoke, ["--mode", "example"])
        self.assertEqual(result["exit_code"], 0, result)
        self.assertEqual(result["stdout"].strip(), "offline")
        self.assertNotIn("example", repr(result))
        self.assertFalse(Path(result["home"]).exists())

    @unittest.skipUnless(sys.platform == "linux", "requires Linux")
    def test_unavailable_guard_fails_closed(self):
        with patch.object(runner, "_GUARD", runner._GUARD.replace("libseccomp.so.2", "pocket-absent.so")):
            result = self.smoke("print('must not run')")
        self.assertEqual(result["exit_code"], 4)
        self.assertEqual(result["stdout"], "")
        self.assertFalse(result["attempted"])

    @guarded
    def test_exit_does_not_spoof_timeout_or_guard(self):
        for status in (124, 125, 126):
            result = self.smoke(f"raise SystemExit({status})")
            self.assertTrue(result["attempted"])
            self.assertFalse(result["timed_out"])
            self.assertEqual(result["exit_code"], status)

    @guarded
    def test_timeout_preserves_partial_output(self):
        result = self.smoke("import time\nprint('ready', flush=True)\ntime.sleep(20)", timeout=0.8)
        self.assertEqual(result["exit_code"], 124, result)
        self.assertTrue(result["timed_out"])
        self.assertIn("ready", result["stdout"])

    @guarded
    def test_bounded_streams_and_nonzero_exit(self):
        result = self.smoke("import sys\nprint('x'*10000)\nsys.stderr.buffer.write(b'\\xff'*9000)\nsys.exit(7)")
        self.assertEqual(result["exit_code"], 7, result)
        self.assertEqual(len(result["stdout"]), 4000)
        self.assertEqual(len(result["stderr"]), 2000)
        result = self.smoke("print('x'*2100000)")
        self.assertEqual(result["exit_code"], 4)
        self.assertTrue(result["output_limit_exceeded"])
        self.assertLessEqual(len(result["stdout"]), 4000)


if __name__ == "__main__":
    unittest.main()
