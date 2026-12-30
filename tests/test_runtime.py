import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ultra.common import Refusal, parse, encode, digest
from ultra.portable import Portable, verify_receipt, exchange
from ultra.runtime import Runtime, STUDY, STUDY_DESC, serve
from ultra import registry
import pocket


class Protocol(unittest.TestCase):
    def setUp(self):
        self.rt=Runtime()
        self.args=dict(route=STUDY, arguments=STUDY_DESC["example_arguments"])
        self.plan=self.rt.tool("pocket_research", self.args)
        self.go=dict(self.args, mode="execute", execute_authorized=True, request_id="r1",
                     plan_sha256=self.plan["plan_sha256"])

    def test_replay_and_changed_arguments(self):
        first=self.rt.tool("pocket_research", self.go)
        self.assertFalse(first["replayed"])
        with patch.object(self.rt,"call",side_effect=AssertionError):
            replay=self.rt.tool("pocket_research", self.go)
            self.assertTrue(replay["replayed"])
            self.assertEqual(first["result"],replay["result"])
            with self.assertRaises(Refusal):
                self.rt.tool("pocket_research",dict(self.go,route="research.vintages"))

    def test_mismatches_and_unknown_services(self):
        for bad in (dict(self.go,execute_authorized=1),dict(self.go,execute_authorized=False),
                    dict(self.go,plan_sha256="different"),dict(self.go,command="anything"),
                    dict(self.go,arguments=dict(self.args["arguments"],seed=27)),
                    dict(self.go,request_id=[])):
            with self.assertRaises(Refusal):
                self.rt.tool("pocket_research",bad)
        for name in ("pocket_invoke","custom_connector","shell"):
            with self.assertRaises(Refusal):
                self.rt.tool(name,self.go)

    def test_lookup(self):
        for name in self.rt.catalog:
            self.assertEqual(self.rt.discover(query=name)["matches"][0]["route"],name)
            self.assertTrue(self.rt.discover(route=name)["can_execute"])
        self.assertEqual(self.rt.discover(query="no-such-zzzzz-zzzzz")["matches"],[])

    def test_stdio(self):
        messages=[]
        def add(i,m,**kw):
            o=dict(jsonrpc="2.0",method=m,params=kw)
            if i is not None:
                o["id"]=i
            messages.append(encode(o)+b"\n")
        add(1,"tools/list")
        add(2,"initialize",protocolVersion="2025-06-18")
        add(None,"notifications/initialized")
        add(3,"tools/list")
        add(4,"tools/call",name="pocket_research",arguments=self.args)
        messages.extend([b"not-json\n",b"x"*524289+b"\n"])
        add(5,"tools/call",name="pocket_research",arguments=self.go)
        add(6,"tools/call",name="pocket_research",arguments=self.go)
        add(7,"tools/call",name="pocket_discover",arguments={"route":[]})
        add(8,"ping")
        proc=subprocess.run([sys.executable,"-IBS",str(ROOT/"pocket.py"),"serve"],input=b"".join(messages),
                            capture_output=True,timeout=10,check=True)
        self.assertEqual(proc.stderr,b"")
        replies=[parse(line) for line in proc.stdout.splitlines()]
        self.assertEqual([d["id"] for d in replies],[1,2,3,4,None,None,5,6,7,8])
        self.assertIn("error",replies[0])
        self.assertEqual(len(replies[2]["result"]["tools"]),2)
        self.assertEqual(parse(replies[3]["result"]["content"][0]["text"]),self.plan)
        self.assertFalse(replies[6]["result"]["isError"])
        self.assertTrue(parse(replies[7]["result"]["content"][0]["text"])["replayed"])
        self.assertTrue(replies[8]["result"]["isError"])
        self.assertEqual(replies[-1]["result"],{})

    def test_strict_json(self):
        for raw in (b'{"a":0,"a":1}',b'{"a":NaN}',b'[1e309]',b'\xff',b'"\x01"',
                    b'['*40+b']'*40,b'"\\ud800"',b' '*524289):
            with self.assertRaises(Refusal):
                parse(raw)

    def test_checked_receipts(self):
        valid=self.rt.tool("pocket_research",self.go)
        self.assertEqual(verify_receipt(valid,STUDY,"execute"),valid)
        for r in (dict(valid,route="another"),dict(valid,result={}),
                  dict(valid,attempted=False),dict(valid,trading_authorized=True)):
            with self.assertRaises(Refusal):
                verify_receipt(r,STUDY,"execute")
        with patch("ultra.runtime.lab.run",return_value={"result_sha256":"bad","result":{}}):
            with self.assertRaises(Refusal):
                self.rt.call(STUDY,self.args["arguments"],"execute")

    def test_no_unsigned_zip(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"Pocket.zip"
            path.write_bytes(b"not a portable zip")
            with patch("ultra.portable.zipfile.ZipFile",side_effect=AssertionError):
                with self.assertRaises(Refusal):
                    Portable(path)

    def test_portable_never_executes_public_route(self):
        p=Portable.__new__(Portable)
        p.routes={"example":{"kind":"public_read"}}
        with patch("ultra.portable.exchange",side_effect=AssertionError):
            with self.assertRaises(Refusal):
                p.batch([("example",{},"execute")])

    def test_malformed_and_duplicate_stdio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"MCPLaunch.py").touch()
            first=encode(dict(jsonrpc="2.0",id=1,result=dict(protocolVersion="2025-06-18")))+b"\n"
            for data in (b"",first,first+first,first+b"{}\n",first+b"x\n",first*3):
                with patch("ultra.portable.subprocess.run",return_value=subprocess.CompletedProcess([],0,data)):
                    with self.assertRaises(Refusal):
                        exchange(root,[("pocket_execute",{})])
            with patch("ultra.portable.subprocess.run",side_effect=subprocess.TimeoutExpired([],1)):
                with self.assertRaises(Refusal):
                    exchange(root,[("pocket_execute",{})])


class Registry(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)/"fixture #? data"
        self.db=self.root/"index/catalog.sqlite"
        self.db.parent.mkdir(parents=True)

    def seed(self):
        c=sqlite3.connect(self.db)
        c.executescript("""
            CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT,origin TEXT,description TEXT,status TEXT);
            CREATE TABLE ref_install(idx INTEGER,class TEXT,installed_status TEXT);
            CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,entrypoint TEXT);
            INSERT INTO records VALUES(1,'local','stat','old','average','bound');
        """)
        for i,status in enumerate(("invocable_now_muse_native_or_connected","public_api_no_key",
                    "metadata_only","downloaded_quarantined_pending_vet_activation","after_connect",
                    "invocable_now","unrecognized"),2):
            c.execute("INSERT INTO records VALUES (?,'skill',?,'old','not instructions','ref')",(i,"ref"+str(i)))
            c.execute("INSERT INTO invoke_registry VALUES (?,'skill',?,?,?)",(i,"ref"+str(i),status,"[]"))
        c.commit()
        c.close()

    def test_absent_and_real_readonly_sqlite(self):
        self.assertEqual(registry.doctor(self.root)["status"],"ABSENT")
        self.assertFalse(self.db.exists())
        self.seed()
        before=self.db.read_bytes()
        report=registry.doctor(self.root)
        self.assertEqual(report["status"],"CONSISTENT")
        self.assertEqual(report["rows"],7)
        self.assertEqual(report["by_state"]["blocked_on_connect"],1)
        self.assertEqual(report["by_state"]["quarantined"],1)
        self.assertEqual(report["by_state"]["claimed_unverified"],1)
        self.assertEqual(report["executed"],0)
        self.assertEqual(registry.counts(self.root)["references"],7)
        self.assertEqual(registry.catalog(self.root,"1",exact=True)[0]["name"],"stat")
        self.assertEqual(registry.catalog(self.root,"%"),[])
        self.assertEqual(registry.listing(self.root,True,None,20),[])
        self.assertEqual(registry.lookup(self.root,"ref4")[0]["invoke_status"],"metadata_only")
        with registry.snapshot(self.root) as c:
            with self.assertRaises(sqlite3.OperationalError):
                c.execute("DELETE FROM records")
        self.assertEqual(self.db.read_bytes(),before)

    def test_registry_integrity(self):
        self.seed()
        c=sqlite3.connect(self.db)
        c.execute("DELETE FROM records WHERE idx=5")
        c.commit()
        self.assertEqual(registry.doctor(self.root)["status"],"REVIEW")
        c.execute("UPDATE invoke_registry SET idx=3 WHERE idx=2")
        c.commit()
        c.close()
        with self.assertRaises(Refusal):
            registry.doctor(self.root)

    def test_invoke_unknown_never_spawns(self):
        self.seed()
        with patch.object(pocket,"ROOT",self.root),patch("subprocess.Popen",side_effect=AssertionError):
            ap=type("Args",(),dict(cmd="invoke",node=None,portable=None,id="5",rest=["--run"]))
            result,code=pocket.dispatch(ap)
            self.assertEqual(code,3)
            self.assertTrue(result["run_refusal"]["refused"])
            ap.id="999"
            with self.assertRaises(Refusal):
                pocket.dispatch(ap)


if __name__=="__main__":
    unittest.main()
