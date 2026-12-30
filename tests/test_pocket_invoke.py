"""Sandbox regressions from d48523e, through the real CLI and a temporary SQLite body."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pocket


class InvokeBoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="pocket-invoke-test-")
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.db=self.root/"index/catalog.sqlite"
        self.db.parent.mkdir()
        self.activated=self.root/"activated"
        self.activated.mkdir()
        self.item=self.activated/"duckdb"
        self.entry=self.fixture(self.item)
        c=sqlite3.connect(self.db)
        c.execute("CREATE TABLE invoke_registry(idx INTEGER PRIMARY KEY,name TEXT,invoke_status TEXT,entrypoint TEXT)")
        c.execute("INSERT INTO invoke_registry VALUES(7866,'duckdb','invocable_now',?)",(json.dumps(self.entry),))
        c.commit()
        c.close()

    @staticmethod
    def fixture(item):
        (item/"venv/bin").mkdir(parents=True)
        (item/"venv/bin/python").symlink_to(sys.executable)
        (item/"venv/pyvenv.cfg").write_text("include-system-site-packages = false\n")
        (item/"requirements.lock.txt").write_text("# synthetic\n")
        (item/"smoke.py").write_text("pass\n")
        return dict(type="python_venv",package=item.name,wave="ULTRA-U1",
                    python=str(item/"venv/bin/python"), smoke=str(item/"smoke.py"),
                    lockfile=str(item/"requirements.lock.txt"))

    def update(self,ep):
        c=sqlite3.connect(self.db)
        c.execute("UPDATE invoke_registry SET entrypoint=? WHERE idx=7866",(json.dumps(ep),))
        c.commit()
        c.close()

    def cli(self,*args):
        with patch.object(pocket,"ROOT",self.root), patch.object(sys,"argv",["pocket.py",*args]):
            return pocket.dispatch(pocket.options())

    def sandbox(self):
        if not pocket.invoke._runtime():
            self.skipTest("Requires Bubblewrap, Linux and libseccomp")

    def test_both_registry_shapes_normalize_to_safe_paths(self):
        self.sandbox()
        item=self.activated/"vectorbt"
        self.fixture(item)
        ep=dict(type="activated_venv",name="vectorbt",venv_python="activated/vectorbt/venv/bin/python",
                smoke="activated/vectorbt/smoke.py",home="activated/vectorbt/home")
        c=sqlite3.connect(self.db)
        c.execute("INSERT INTO invoke_registry VALUES(7925,'vectorbt','invocable_now_activated_venv',?)",
                  (json.dumps([ep]),))
        c.commit()
        c.close()
        for selector,name in (("7866","duckdb"),("vectorbt","vectorbt")):
            out,code=self.cli("invoke",selector)
            self.assertEqual(code,0)
            self.assertTrue(out["exec"]["runnable"])
            self.assertEqual(out["exec"]["entrypoint"]["dir"],"activated/"+name)
            self.assertNotIn("run",out)

    def test_outside_paths_and_symlinked_smoke_are_refused(self):
        external=self.root/"outside.py"
        external.write_text("pass\n")
        self.update(dict(self.entry,smoke=str(external)))
        self.assertNotEqual(self.cli("invoke","7866","--run")[1],0)
        self.update(self.entry)
        script=self.item/"smoke.py"
        script.unlink()
        script.symlink_to(external)
        self.assertNotEqual(self.cli("invoke","7866","--run")[1],0)

    def test_non_python_interpreter_and_escaping_home_are_refused(self):
        self.update(dict(self.entry,home=str(self.root/"outside-home")))
        self.assertNotEqual(self.cli("invoke","duckdb","--run")[1],0)
        self.update(self.entry)
        python=self.item/"venv/bin/python"
        python.unlink()
        python.symlink_to("/bin/sh")
        self.assertNotEqual(self.cli("invoke","duckdb","--run")[1],0)

    def test_runner_scrubs_parent_keys_and_hides_host_home_and_network(self):
        self.sandbox()
        host=self.root/"host-file"
        host.write_text("must not be visible")
        body=("import os,socket\n"
              f"assert not os.path.exists({str(host)!r})\n"
              "assert 'SYNTHETIC_PARENT_ONLY' not in os.environ\n"
              "try: socket.socket()\n"
              "except PermissionError: pass\n"
              "else: raise SystemExit(20)\n"
              "print('private smoke detail')\n")
        (self.item/"smoke.py").write_text(body)
        with patch.dict("os.environ",{"SYNTHETIC_PARENT_ONLY":"canary"}):
            result,code=self.cli("invoke","duckdb","--run","--timeout","5")
        self.assertEqual(code,0,result)
        receipt=result["run"]
        self.assertFalse(receipt["trading_authorized"])
        self.assertFalse(receipt["external_actions"])
        self.assertTrue(receipt["network_isolated"])
        self.assertEqual(receipt["entrypoint_sha256"],hashlib.sha256(body.encode()).hexdigest())
        self.assertNotIn("private smoke detail",json.dumps(receipt))
        self.assertEqual(receipt["stdout_sha256"],hashlib.sha256(b"private smoke detail\n").hexdigest())

    def test_timeout_kills_synthetic_child(self):
        self.sandbox()
        (self.item/"smoke.py").write_text("import time\ntime.sleep(5)\n")
        out,code=self.cli("invoke","7866","--run","--timeout","0.1")
        self.assertEqual(code,124,out)
        self.assertTrue(out["run"]["timed_out"])

    def test_output_is_bounded_and_only_digested(self):
        self.sandbox()
        (self.item/"smoke.py").write_text("import sys\nsys.stdout.write('x'*(5*1024*1024))\n")
        out,code=self.cli("invoke","7866","--run","--timeout","5")
        self.assertEqual(code,125,out)
        self.assertTrue(out["run"]["output_limited"])
        self.assertLessEqual(out["run"]["observed_bytes"],pocket.invoke.MAX_BYTES+8192)
        self.assertIn("stdout_sha256",out["run"])
        self.assertNotIn("x"*100,json.dumps(out))

    def test_smoke_arguments_and_invalid_timeouts_fail_closed(self):
        for args in (("--","--live"),("--timeout","inf"),("--timeout=0",),("--run",)):
            with patch("subprocess.Popen",side_effect=AssertionError):
                out,code=self.cli("invoke","7866","--run",*args)
                self.assertNotEqual(code,0)
                self.assertTrue(out["run_refusal"]["refused"])

    def test_source_checkout_without_archive_body_explains_restore_step(self):
        self.db.unlink()
        result,code=self.cli("counts")
        self.assertEqual(code,0)
        self.assertEqual(result["registry"],"ABSENT")
        self.assertIn("restore.py",result["next_step"])
        self.assertGreater(result["local_runtime"]["builtin_local"],0)
        self.assertFalse(self.db.exists())


if __name__=="__main__":
    unittest.main()
