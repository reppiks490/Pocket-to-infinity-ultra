import json, tempfile, unittest, pathlib, subprocess, sys
from receipt_journal import Journal, GENESIS
from pocket_executor import digest, Refused
class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=pathlib.Path(self.tmp.name)/'receipts'
        self.j=Journal(self.path)
        self.r={'request_id':'r1','route':'math.summary','status':'EXECUTED','attempted':True,'duration_ms':0,'result_sha256':'a'*64}
    def tearDown(self): self.tmp.cleanup()
    def test_duplicate_keys_with_valid_pinned_head(self):
        h=self.j.append(self.r);raw=self.path.read_text().replace('"status":"EXECUTED"','"status":"REFUSED","status":"EXECUTED"')
        self.path.write_text(raw)
        with self.assertRaises(Refused): self.j.read(h)
    def test_recomputed_chain_cannot_admit_raw_fields(self):
        r={**self.r,'raw_result':{'private':'value'}}
        b={'sequence':1,'previous':GENESIS,'receipt':r}; h=digest(b)
        self.path.write_text(json.dumps([{**b,'entry_sha256':h}]))
        with self.assertRaises(Refused): self.j.read(h)
    def test_invalid_fields_never_replace(self):
        h=self.j.append(self.r);before=self.path.read_bytes()
        for key,value in [('route',{'opaque':1}),('status', ['EXECUTED']),('attempted',1),('duration_ms',-1),('result_sha256','raw'),('request_id','x'*129),('mode','unknown'),('started_at','secret payload'),('evidence_grade',{'data':'raw'})]:
            with self.subTest(key=key):
                new={**self.r,'request_id':'r2',key:value}
                with self.assertRaises(Refused): self.j.append(new,h)
                self.assertEqual(before,self.path.read_bytes())
                self.assertFalse(self.j.lock.exists())
    def test_valid_redaction_and_replay(self):
        h=self.j.append({**self.r,'result':{'private':'value'}})
        self.assertEqual(self.j.append(self.r,h),h)
        self.assertNotIn('private',self.path.read_text())
    def test_unicode_invalid_and_nonfinite_is_refused(self):
        for k,v in [('request_id','\ud800'),('duration_ms',float('inf'))]:
            with self.assertRaises(Refused): self.j.append({**self.r,k:v})
        self.assertFalse(self.path.exists())
    def test_corrupt_journal_blocks_stdio_start_without_rewriting(self):
        self.j.append(self.r)
        self.path.write_text(self.path.read_text().replace('"status":"EXECUTED"','"status":"REFUSED","status":"EXECUTED"'))
        before=self.path.read_bytes()
        q={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[1,3]},"mode":"execute"}}}
        server=[sys.executable,str(pathlib.Path(__file__).with_name('mcp_stdio.py')),"--receipt-log",str(self.path)]
        proc=subprocess.run(server,input=json.dumps(q)+"\n",text=True,capture_output=True,timeout=15)
        self.assertNotEqual(proc.returncode,0);self.assertEqual(proc.stdout,'');self.assertEqual(self.path.read_bytes(),before)
    def test_actual_stdio_workflow_pause_and_cancel_receipts(self):
        steps=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[2,4]}}]
        def cmd(i,controls):
            return {"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"steps":steps,"controls":controls,"mode":"execute"}}}
        server=[sys.executable,str(pathlib.Path(__file__).with_name('mcp_stdio.py')),"--receipt-log",str(self.path)]
        proc=subprocess.run(server,input="\n".join(map(json.dumps,[cmd(1,{'max_new_steps':1}),cmd(2,{'cancel':True})]))+"\n",text=True,capture_output=True,check=True,timeout=15)
        responses=[json.loads(json.loads(x)['result']['content'][0]['text']) for x in proc.stdout.splitlines()]
        self.assertEqual([r['status'] for r in responses],['WORKFLOW_PAUSED','WORKFLOW_CANCELLED'])
        rows,head=self.j.read(responses[-1]['journal_head_sha256'])
        self.assertEqual([r['receipt']['status'] for r in rows],['WORKFLOW_PAUSED','WORKFLOW_CANCELLED'])
        self.assertNotIn('steps',self.path.read_text());self.assertNotIn('checkpoint',self.path.read_text())
if __name__=='__main__': unittest.main()
