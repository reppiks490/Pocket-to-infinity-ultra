"""Only temporary, first-party fixtures. No body, external registry or credential needed."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Pocket(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=os.getenv("TMPDIR") or Path.home())
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Pocket copy"
        self.root.mkdir()
        for name in ("pocket.py", "activation.py", "offline_cli.py", "skill_audit.py", "readiness.py"):
            shutil.copyfile(ROOT / name, self.root / name)
        (self.root / "reports").mkdir()
        for report in ("REPORT-ACTIVATION-WAVE-U2.md", "APPROVAL-WAVE-U2-2026-12-30.json"):
            shutil.copyfile(ROOT / "reports" / report, self.root / "reports" / report)
        shutil.copytree(ROOT / "offline", self.root / "offline")
        self.env = {"HOME": temp.name, "TMPDIR": temp.name, "PATH": os.environ["PATH"], "LANG": "C.UTF-8",
                    "POCKET_PARENT_ONLY": "synthetic marker", "HTTP_PROXY": "synthetic marker"}

    def cli(self, *args, code=0, stdin=None):
        p = subprocess.run([sys.executable, "-I", "-B", self.root / "pocket.py", *args],
                           env=self.env, capture_output=True, input=stdin, timeout=25, cwd=self.root.parent)
        self.assertFalse(p.stderr, p.stderr[:200])
        self.assertEqual(p.returncode, code, p.stdout[:650])
        self.assertNotIn(b"synthetic marker", p.stdout)
        return json.loads(p.stdout)

    def body(self):
        db = self.root / "index/catalog.sqlite"
        db.parent.mkdir()
        self.db = db
        c = sqlite3.connect(db)
        self.addCleanup(c.close)
        c.executescript("""
        CREATE TABLE records(idx INTEGER, kind TEXT, name TEXT, description TEXT, origin TEXT, url TEXT, status TEXT);
        CREATE TABLE invoke_registry(idx INTEGER, kind TEXT, name TEXT, invoke_status TEXT, entrypoint TEXT, blocker TEXT, installed_path TEXT);
        CREATE TABLE ref_install(idx INTEGER, class TEXT, installed_status TEXT);
        INSERT INTO records VALUES(100,'local','bound.local','hello','offline',NULL,'ready');
        INSERT INTO records VALUES(101,'remote','bound.remote','hello','public',NULL,'ready');
        """)
        act = self.root / "activated/example"
        (act / "venv/bin").mkdir(parents=True)
        (act / "venv/pyvenv.cfg").write_text("home = "+str(Path(sys.executable).resolve().parent)+"\n")
        (act / "venv/bin/python").symlink_to(sys.executable)
        self.script = act / "smoke.py"
        self.script.write_text("""import os,sys
assert not any(x in os.environ for x in ['POCKET_PARENT_ONLY','HTTP_PROXY','NODE_OPTIONS'])
assert sys.flags.isolated and sys.dont_write_bytecode
assert os.path.dirname(os.environ['HOME']) == os.getcwd()
assert os.path.dirname(os.environ['TMPDIR']) == os.getcwd()
assert sys.stdin.read() == ''
print('fixture-success')
""")
        self.ep = {"type": "python_venv", "python": "activated/example/venv/bin/python", "smoke": "activated/example/smoke.py"}
        def row(idx, status="invocable_now", name=None, ep=None):
            entry = self.ep if ep is None else ep
            name = name or "item"+str(idx)
            c.execute("INSERT INTO records VALUES(?,'tool',?,'descr','test',NULL,'available')", (idx, name))
            c.execute("INSERT INTO invoke_registry VALUES(?,'tool',?,?,?,'test condition',NULL)",
                      (idx, name, status, json.dumps(entry)))
            c.commit()
        self.row = row
        row(1)
        row(2, "invocable_now_activated_venv", ep=[{"type": "activated_venv", "smoke": str(self.script),
                                                  "venv_python": str(act / "venv/bin/python")}])
        row(3, "invocable_now_muse_native_or_connected")
        row(4, "public_api_no_key")
        row(5, "downloaded_quarantined_pending_vet_activation")
        row(6, "invocable_now_stale")
        row(7, "needs_connection")
        row(8, "metadata_only")
        row(7887)
        row(7879)

    def test_quarantined_snapshot_queue(self):
        empty = self.cli("queue")
        self.assertEqual(empty["sample_counts"], {"unknown": 20})
        self.assertEqual(empty["candidates"], 20)
        self.assertEqual(empty["dispatches"], 0)
        self.assertEqual(empty["approval"], "owner_authorization_recorded")
        self.assertEqual(len(empty["approval_record_sha256"]), 64)
        self.body()
        self.row(9344, "downloaded_quarantined_pending_vet_activation")
        before = self.db.read_bytes()
        r = self.cli("queue", "--body", self.root)
        self.assertEqual(r["sample_counts"], {"quarantined": 1, "missing": 19})
        self.assertEqual(r["activated"], 0)
        self.assertEqual(before, self.db.read_bytes())
        self.row(9344, "invocable_now")
        self.cli("queue", code=4)

    def test_queue_approval_is_separate_from_activation(self):
        approval = self.root / "reports" / "APPROVAL-WAVE-U2-2026-12-30.json"
        original = approval.read_text()
        approval.unlink()
        missing = self.cli("queue")
        self.assertEqual(missing["approval"], "separate_explicit_approval_required")
        self.assertEqual(missing["dispatches"], 0)
        approval.write_text(original)
        approval.write_text(original.replace('"status": "authorized_not_activated"',
                                             '"status": "activated"'))
        invalid = self.cli("queue")
        self.assertEqual(invalid["approval"], "invalid_approval_record")
        self.assertEqual(invalid["activated"], 0)
        self.assertEqual(invalid["registry_changes"], 0)

    def test_search_counts_get_without_body(self):
        d = self.cli("doctor")
        self.assertIsNone(d["total"])
        self.assertEqual(d["offline"]["registered"], 83)
        self.assertEqual(len(self.cli("routes-list", "--invocable", "--limit", "200")), 83)
        self.assertEqual(self.cli("search", "ultra.validation.point")[0]["name"], "ultra.validation.point")
        self.assertEqual(self.cli("get", "1234", code=4)["error_code"], "CATALOG_UNAVAILABLE")
        self.assertEqual(self.cli("routes-list", "--limit", "-1", code=3)["error_code"], "INVALID_LIMIT")
        self.assertFalse((self.root / "index").exists())

    def test_intent_exec_and_bad_inputs(self):
        name = "ultra.validation.point"
        args = '{"actual":[2,4],"predicted":[1,5]}'
        self.assertEqual(self.cli("suggest", "forecast accuracy bias and RMSE")["candidates"][0]["id"], name)
        self.assertEqual(self.cli("suggest", "send email to team")["action"], "host_required")
        self.assertIn("example", self.cli("invoke", name))
        self.assertEqual(self.cli("execute", name, args, "--plan")["attempt_count"], 0)
        r = self.cli("invoke", name, "--run", "--args", "-", stdin=args.encode())
        self.assertEqual(r["result"]["mae"], 1)
        self.assertTrue(r["offline"] and r["validated_output"])
        for value in ('{"a":5,"a":6}', '{"actual":[1e309]}', '{', '{"actual":[1],"predicted":[]}', '[]'):
            self.assertEqual(self.cli("execute", name, value, code=3)["status"], "REFUSED")
        self.cli("execute", "ultra.unregistered", "{}", code=3)

    def test_component_refusal_and_legacy_independence(self):
        f = self.root / "offline/forge/synthesis.mjs"
        f.write_text(f.read_text()+"\n")
        self.assertEqual(self.cli("describe", "ultra.validation.point", code=4)["error_code"], "COMPONENT_INVALID")
        self.body()
        self.assertEqual(self.cli("get", "1")[0]["name"], "item1")

    def test_inventory_is_read_only(self):
        self.body()
        before = self.db.read_bytes()
        info = self.cli("counts")
        self.assertEqual((info["total"], info["executable"], info["references"]), (12, 2, 10))
        self.assertEqual(info["registry"]["distinct_valid_smoke_paths"], 1)
        self.assertEqual(info["registry"]["classes"]["quarantined"], 1)
        self.assertEqual(info["registry"]["classes"]["policy_blocked"], 2)
        self.assertEqual([r["idx"] for r in self.cli("routes-list", "--invocable")], [1, 2, 3, 4])
        self.assertEqual(self.cli("get", "item2")[0]["idx"], 2)
        self.assertEqual(self.cli("search", "item1")[0]["idx"], 1)
        self.assertEqual(before, self.db.read_bytes())

    def test_no_fallthrough_or_fake_status(self):
        self.body()
        for i in [3, 4, 5, 6, 7, 8, 7879, 7887]:
            response = self.cli("invoke", str(i), "--run", code=3)
            self.assertEqual(response["run_refusal"]["blocker"], "test condition")
        self.cli("invoke", "unregistered", "--run", code=3)
        self.row(9, name="item1")
        self.cli("invoke", "item1", "--run", code=2)
        self.cli("invoke", "1", "--run", "--timeout", "nan", code=3)
        self.cli("invoke", "2", "--run", "--", "--arbitrary", code=3)
        self.assertFalse((self.script.parent / "home").exists())

    def test_path_refusals(self):
        self.body()
        for i, patch in enumerate([{"home": str(self.root.parent)}, {"python": "/bin/true"},
                {"python": "activated/else/venv/bin/python"}, {"smoke": "activated/example/../example/smoke.py"},
                {"smoke": 5}, {"lockfile": "activated/example/missing"}], 15):
            self.row(i, ep={**self.ep, **patch})
            self.cli("invoke", str(i), "--run", code=4)
        home = self.script.parent / "home"
        home.symlink_to(self.root.parent)
        self.cli("invoke", "1", "--run", code=4)
        home.unlink()
        original = self.script.with_suffix(".txt")
        self.script.rename(original)
        self.script.symlink_to(original)
        self.cli("invoke", "1", "--run", code=4)

    def test_smoke_health_timeout_and_bound(self):
        self.body()
        for idx in ("1", "item2"):
            r = self.cli("invoke", idx, "--run")["run"]
            self.assertEqual(r["output_sha256"]["stdout"], hashlib.sha256(b"fixture-success\n").hexdigest())
            self.assertTrue(r["network_namespace"])
        self.script.write_text("import time\ntime.sleep(12)\n")
        self.assertTrue(self.cli("invoke", "1", "--run", "--timeout", ".05", code=124)["run"]["timed_out"])
        self.script.write_text("print('x'*1200000)\n")
        self.assertEqual(self.cli("invoke", "1", "--run", code=4)["run"]["stop_reason"], "output_limit")

    def test_original_bridge(self):
        self.body()
        app = self.root / "app"
        app.mkdir()
        bridge = app / "MCPLaunch.py"
        bridge.write_text("""import sys,json,os
assert 'HTTP_PROXY' not in os.environ and 'POCKET_PARENT_ONLY' not in os.environ
arg=json.loads(sys.stdin.readlines()[2])['params']['arguments']
print(json.dumps({'jsonrpc':'2.0','id':2,'result':{'structuredContent':arg}}))
""")
        self.assertEqual(self.cli("invoke", "100", "--run", "--args", '{"n":1}')["arguments"]["n"], 1)
        self.assertEqual(self.cli("invoke", "bound.remote")["mode"], "plan")
        self.assertEqual(self.cli("execute", "bound.local", "{}")["mode"], "execute")
        bridge.write_text("print('not JSON')\n")
        self.cli("routes", "hello", code=4)

    def test_stdio_python_entry(self):
        msg = {"jsonrpc":"2.0", "method":"tools/list", "id":1}
        data = self.cli("mcp", stdin=(json.dumps(msg)+"\n").encode())
        self.assertEqual(len(data["result"]["tools"]), 6)


if __name__ == "__main__":
    unittest.main()
