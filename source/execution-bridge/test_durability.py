import json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from receipt_journal import Journal,GENESIS
from pocket_executor import Refused,ProviderError
from mcp_stdio_client import StdioTransport
from mcp_http import MCPClient
def receipt(i,**kwargs):return {"request_id":f"r{i}","route":"math.summary","status":"EXECUTED","result":{"secret":"do not persist"},"result_sha256":str(i)*64,**kwargs}
class JournalTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name)/"journal.json";self.j=Journal(self.p)
    def tearDown(self):self.t.cleanup()
    def test_two_entries_and_redaction(self):
        h1=self.j.append(receipt(1));h2=self.j.append(receipt(2),h1)
        rows,head=self.j.read(h2);self.assertEqual(len(rows),2);self.assertEqual(head,h2)
        self.assertNotIn("secret",self.p.read_text())
    def test_idempotent_and_conflicting_replay(self):
        a=self.j.append(receipt(1));self.assertEqual(self.j.append(receipt(1)),a)
        with self.assertRaises(Refused):self.j.append(receipt(1,status="FAILED"))
        self.assertEqual(len(self.j.read()[0]),1)
    def test_tampered_entry(self):
        self.j.append(receipt(1));x=json.loads(self.p.read_text());x[0]["receipt"]["status"]="CHANGED";self.p.write_text(json.dumps(x))
        with self.assertRaises(Refused):self.j.read()
    def test_truncated_valid_tail_needs_pinned_head(self):
        h1=self.j.append(receipt(1));h2=self.j.append(receipt(2));rows=json.loads(self.p.read_text());self.p.write_text(json.dumps(rows[:1]))
        self.assertEqual(self.j.read(h1)[1],h1)
        with self.assertRaises(Refused):self.j.read(h2)
    def test_atomic_fault_before_replace(self):
        h=self.j.append(receipt(1))
        def fault():raise RuntimeError("simulated write interruption")
        with self.assertRaises(RuntimeError):self.j.append(receipt(2),before_replace=fault)
        self.assertEqual(self.j.read(h)[1],h);self.assertFalse(self.j.lock.exists())
        self.assertNotEqual(self.j.append(receipt(2)),h)
    def test_actual_process_exit_before_replace(self):
        h=self.j.append(receipt(1))
        cmd="import os,sys;from receipt_journal import Journal;Journal(sys.argv[1]).append({'request_id':'r2','status':'EXECUTED'},before_replace=lambda:os._exit(23))"
        p=subprocess.run([sys.executable,"-c",cmd,str(self.p)],cwd=str(Path(__file__).resolve().parent),capture_output=True,timeout=5)
        self.assertEqual(p.returncode,23);self.assertEqual(self.j.read(h)[1],h)
        self.assertTrue(self.j.lock.exists())
        with self.assertRaises(Refused):self.j.append(receipt(2))
        self.j.lock.unlink() # explicit operator recovery of test-owned stale lock after process verified exited
        h2=self.j.append(receipt(2));self.assertNotEqual(h,h2);self.assertEqual(len(self.j.read(h2)[0]),2)
    def test_live_mcp_log(self):
        q={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[1,3]},"mode":"execute"}}}
        p=subprocess.run([sys.executable,"mcp_stdio.py","--receipt-log",str(self.p)],input=json.dumps(q)+"\n",text=True,capture_output=True,check=True,timeout=10)
        out=json.loads(json.loads(p.stdout)["result"]["content"][0]["text"]);self.assertEqual(out["status"],"EXECUTED")
        rows,head=self.j.read(out["journal_head_sha256"]);self.assertEqual(len(rows),1);self.assertNotIn("result",rows[0]["receipt"])
class ProcessTests(unittest.TestCase):
    def test_unresponsive_provider_closed(self):
        with tempfile.TemporaryDirectory() as td:
            t=StdioTransport([sys.executable,"-c","import time;time.sleep(60)"],td,timeout_s=.15)
            c=MCPClient(t)
            with self.assertRaisesRegex(ProviderError,"timed out"):c.initialize()
            self.assertIsNotNone(t.process.poll());self.assertTrue(t.poisoned)
            with self.assertRaises(ProviderError):c.initialize()
    def test_bad_output_connection_closed(self):
        with tempfile.TemporaryDirectory() as td:
            t=StdioTransport([sys.executable,"-u","-c","import sys,time;sys.stdin.readline();print('{\\\"jsonrpc\\\":\\\"2.0\\\",\\\"id\\\":\\\"bad\\\",\\\"result\\\":{}}');time.sleep(60)"],td,timeout_s=1)
            c=MCPClient(t)
            try:
                with self.assertRaisesRegex(ProviderError,"identity mismatch"):c.initialize()
                self.assertIsNotNone(t.process.poll())
            finally:t.close()
if __name__=="__main__":unittest.main()
