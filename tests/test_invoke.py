"""Only synthetic fixtures. Run with python3 -I -B -S tests/test_invoke.py."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ultra import invoke


class Guards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rec = self.fixture("duckdb")

    def fixture(self, name):
        d = self.root / "activated" / name
        v = d / "venv"
        (v / "bin").mkdir(parents=True)
        (v / "pyvenv.cfg").write_text("include-system-site-packages = false\n")
        (v / "bin/python3").symlink_to(sys.executable)
        (v / "bin/python").symlink_to("python3")
        (d / "smoke.py").write_text("print('synthetic')\n")
        (d / "requirements.lock.txt").write_text("# fixture only\n")
        if name == "vectorbt":
            return dict(idx=7925, invoke_status="invocable_now_activated_venv",
                        entrypoint=[dict(type="activated_venv", name=name,
                                         venv_python=str(v/"bin/python"), smoke=str(d/"smoke.py"),
                                         home=str(d/"home"))])
        return dict(idx=7866, invoke_status="invocable_now",
                    entrypoint=dict(type="python_venv", package=name, wave="ULTRA-U1",
                                    python=str(v/"bin/python"), smoke=str(d/"smoke.py"),
                                    lockfile=str(d/"requirements.lock.txt")))

    def call(self, records=None, args=None):
        return invoke.handle(self.root, records if records is not None else [self.rec],
                             ["--run"] if args is None else args)

    def require_guard(self):
        if not invoke._runtime():
            self.skipTest("Requires Linux, trusted Bubblewrap and libseccomp")

    def script(self, text):
        Path(self.rec["entrypoint"]["smoke"]).write_text(text)

    def test_both_shapes_and_venv_site(self):
        self.require_guard()
        package = self.root / "activated/duckdb/venv/lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"
        package.mkdir(parents=True)
        (package / "fixture_only.py").write_text("answer = 42")
        (package / "hook.pth").write_text("import os; os._exit(13)\n")
        self.script("import fixture_only\nassert fixture_only.answer == 42\n")
        one = self.fixture("vectorbt")
        for row in [one, self.rec]:
            row["entrypoint"] = json.dumps(row["entrypoint"])
            out, code = self.call([row])
            self.assertEqual(code, 0, out)
            self.assertTrue(out["exec"]["runnable"])
            self.assertIn("linux-seccomp", out["run"]["offline_guard"])
            self.assertNotIn("stderr", out["run"])

    def test_home_and_output(self):
        self.require_guard()
        self.script("""import os,sys
from pathlib import Path
assert 'DUMMY_PARENT_DATA' not in os.environ
assert sys.stdin.read() == '' and len(sys.argv)==1
home = Path.home()
assert home.parent == Path.cwd() and not list(home.iterdir())
(home/'scratch').write_text('synthetic')
print('synthetic private stream')
sys.stderr.write('synthetic error stream')
raise SystemExit(7)
""")
        self.rec["blocker"] = "synthetic private registry note"
        with patch.dict(os.environ, {"DUMMY_PARENT_DATA":"synthetic private env"}):
            for _ in range(2):
                out, code = self.call()
                self.assertEqual(code, 7, out)
                self.assertNotIn("synthetic", json.dumps(out))
                self.assertNotIn(str(self.root), json.dumps(out))
                self.assertEqual(list((self.root / "activated").glob(".pocket-*")), [])

    def test_no_network_namespace_or_process(self):
        self.require_guard()
        # Create no connections, only ask whether the initial syscall is denied.
        self.script("""import os,socket
for operation in (socket.socket,os.fork,os.setsid):
    try: operation()
    except PermissionError: pass
    else: raise SystemExit(19)
""")
        self.assertEqual(self.call()[1], 0)

    def test_threads_inherit_network_denial(self):
        self.require_guard()
        if os.uname().machine not in ("x86_64", "aarch64"):
            self.skipTest("Thread filter unavailable on this architecture")
        self.script("""import threading,socket
seen=[]
def probe():
    try: socket.socket()
    except PermissionError: seen.append(True)
t=threading.Thread(target=probe)
t.start()
t.join()
assert seen == [True]
""")
        self.assertEqual(self.call()[1], 0)

    def test_no_ordinary_cross_tree_io(self):
        self.require_guard()
        self.script("""from pathlib import Path
outside=Path.cwd().parent/'duckdb'/'requirements.lock.txt'
for mode in ('r', 'w'):
    try: outside.open(mode)
    except PermissionError: pass
    else: raise SystemExit(18)
""")
        self.assertEqual(self.call()[1], 0)

    def test_timeout_and_output_limit(self):
        self.require_guard()
        self.script("import time\ntime.sleep(4)")
        out, code = self.call(args=["--run", "--timeout=0.05"])
        self.assertEqual(code, 124, out)
        self.assertTrue(out["run"]["timed_out"])
        for channel in ("stdout", "stderr"):
            self.script(f"import sys\nsys.{channel}.write('X'*300000)")
            out, code = self.call(args=["--timeout", "3", "--run"])
            self.assertEqual(code, 125, out)
            self.assertTrue(out["run"]["output_limited"])
            self.assertTrue(out["run"][channel+"_truncated"])
            self.assertEqual(out["run"][channel+"_bytes"], invoke.MAX_BYTES)
            self.assertLessEqual(out["run"]["observed_bytes"], invoke.MAX_BYTES+8192)

    def test_hidden_host_and_readonly_mounts(self):
        self.require_guard()
        marker = self.root / "synthetic-host-only"
        marker.write_text("fixture")
        # os.stat checks visibility independently of the audit hook on open.
        self.script(f"""import os, sys
from pathlib import Path
for path in ({str(marker)!r}, '/etc/passwd', '/proc/self', '/item/home', '/item/requirements.lock.txt'):
    assert not os.path.exists(path)
for path in (sys.prefix, __file__):
    assert os.statvfs(path).f_flag & os.ST_RDONLY
assert os.getcwd() == '/work'
assert Path.home() == Path('/work/home')
assert os.statvfs('/work').f_blocks*os.statvfs('/work').f_frsize <= 64*1024**2
""")
        out, code = self.call()
        self.assertEqual(code, 0, out)
        self.assertEqual(marker.read_text(), "fixture")

    def test_receipt_digests(self):
        self.require_guard()
        script = "import sys; print(42); sys.stderr.write('private')"
        self.script(script)
        out, code = self.call()
        self.assertEqual(code, 0, out)
        receipt = out["run"]
        self.assertTrue(receipt["network_isolated"])
        self.assertFalse(receipt["trading_authorized"] or receipt["external_actions"])
        for channel, payload in (("stdout", b"42\n"), ("stderr", b"private"), ("entrypoint", script.encode())):
            self.assertNotIn(channel, receipt)
            self.assertEqual(receipt[channel+"_sha256"], hashlib.sha256(payload).hexdigest())
            if channel != "entrypoint":
                self.assertEqual(receipt[channel+"_bytes"], len(payload))
                self.assertFalse(receipt[channel+"_truncated"])

    def test_untrusted_sandbox(self):
        with patch.object(invoke, "_BWRAP", self.root/"untrusted"), patch.object(subprocess, "Popen", side_effect=AssertionError):
            for mode in ("absent", "symlink"):
                if mode == "symlink":
                    invoke._BWRAP.symlink_to(sys.executable)
                self.assertEqual(self.call()[1], 4)

    def test_sandbox_setup_failure(self):
        self.require_guard()
        original = invoke._sandbox
        def missing_mount(*args):
            cmd = original(*args)
            cmd[1:1] = ["--ro-bind", str(self.root / "absent"), "/absent"]
            return cmd
        with patch.object(invoke, "_sandbox", missing_mount):
            out, code = self.call()
        self.assertEqual(code, 4, out)
        self.assertFalse(out["run"]["network_isolated"])
        self.assertNotIn(str(self.root), json.dumps(out))
        self.assertEqual(out["run"]["termination"], "OFFLINE_GUARD_OR_BOOTSTRAP_FAILED")

    def test_interrupt_cleanup(self):
        self.require_guard()
        self.script("import time\ntime.sleep(20)")
        with patch.object(invoke.selectors.DefaultSelector, "select", side_effect=KeyboardInterrupt):
            out, code = self.call()
        self.assertEqual((code, out["run"]["termination"]), (130, "INTERRUPTED"))
        self.assertEqual(list((self.root / "activated").glob(".pocket-*")), [])

    def test_unsafe_arguments(self):
        with patch.object(subprocess, "Popen", side_effect=AssertionError):
            for extra in (["--", "-c"],["--run"],["other"],["--timeout"],["--timeout","nan"],
                          ["--timeout=-1"],["--timeout=0"],["--timeout=301"],["--timeout=1","--timeout=2"]):
                self.assertEqual(self.call(args=["--run"]+extra)[1],2)
            self.assertEqual(self.call([self.rec, self.rec])[1],2)
            self.assertEqual(self.call(args=[])[1],0)

    def test_exact_registry_authority(self):
        with patch.object(subprocess, "Popen", side_effect=AssertionError):
            for fields in (dict(idx=7879), dict(idx=7887), dict(idx=9327),
                           dict(invoke_status="invocable_now_extra"), dict(invoke_status="public_api_no_key"),
                           dict(invoke_status="downloaded_quarantined_pending_vet_activation"),
                           dict(quarantined=True), dict(blocker="HARD BLOCK"), dict(entrypoint="{bad"),
                           dict(entrypoint='{"type":"a","type":"python_venv"}'),
                           dict(entrypoint=[self.rec["entrypoint"]]*2)):
                out, code = self.call([dict(self.rec, **fields)])
                self.assertEqual(code, 3, out)
                self.assertTrue(out["run_refusal"]["refused"])
            for changes in (dict(wave="ULTRA-U2"), dict(package="unknown"), dict(type="activated_venv"),
                            dict(args=["script"]), dict(env={"HOME":"bad"})):
                row = dict(self.rec, entrypoint=dict(self.rec["entrypoint"], **changes))
                self.assertEqual(self.call([row])[1],3)

    def test_missing_sandbox(self):
        with patch.object(invoke, "_runtime", return_value=False), patch.object(subprocess, "Popen", side_effect=AssertionError):
            out, code = self.call()
            self.assertEqual(code, 4)
            self.assertFalse(out["exec"]["runnable"])

    def test_reject_cross_tree_and_traversal(self):
        self.require_guard()
        other = self.fixture("polars")
        for key in ("python", "smoke", "lockfile"):
            bad = copy.deepcopy(self.rec)
            bad["entrypoint"][key] = other["entrypoint"][key]
            self.assertEqual(self.call([bad])[1],4)
        for key, value in [("smoke","activated/duckdb/../duckdb/smoke.py"),
                           ("smoke","/tmp/file.py"), ("home",str(self.root)), ("python",sys.executable)]:
            bad = copy.deepcopy(self.rec)
            bad["entrypoint"][key] = value
            self.assertEqual(self.call([bad])[1],4)

    def test_reject_symlinks_and_hardlinks(self):
        self.require_guard()
        other = self.fixture("polars")
        py = Path(self.rec["entrypoint"]["python"])
        py.unlink()
        py.symlink_to(other["entrypoint"]["python"])
        self.assertEqual(self.call()[1],4)
        py.unlink()
        py.symlink_to(sys.executable)
        src = Path(self.rec["entrypoint"]["smoke"])
        original = src.with_suffix(".orig")
        src.rename(original)
        src.symlink_to(original)
        self.assertEqual(self.call()[1],4)
        src.unlink()
        os.link(original, src)
        self.assertEqual(self.call()[1],4)
        src.unlink()
        original.rename(src)
        tree = self.root / "activated"
        tree.rename(self.root / "outside")
        tree.symlink_to(self.root / "outside",target_is_directory=True)
        self.assertEqual(self.call()[1],4)


if __name__ == "__main__":
    unittest.main()
