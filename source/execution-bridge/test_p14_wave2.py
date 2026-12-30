import json,os,sys,subprocess,tempfile,unittest,shutil
from pathlib import Path
from pocket_executor import Executor,Refused,digest
from evidence_manifest import EvidenceLedger,runtime_identity

class ReplayCompare(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.source=Path(__file__).parent
  self.identity=runtime_identity(self.source);self.a=EvidenceLedger(self.root/'a.json',self.identity)
  other=json.loads(json.dumps(self.identity));other['files']['execution-bridge/pocket_executor.py']='1'*64;other['sha256']=digest(other['files']);self.b=EvidenceLedger(self.root/'b.json',other)
 def tearDown(self):self.t.cleanup()
 def raw(self,values=[1,3]):return Executor().run('math.summary',{'values':values},'execute')
 def test_cross_revision_comparison_never_promotes(self):
  from evidence_manifest import compare_results
  a,b=self.raw(),self.raw();ah=self.a.append(a,'runtime');bh=self.b.append(b,'fixture')
  c=compare_results(self.a.export(ah),ah,a['request_id'],self.b.export(bh),bh,b['request_id'])
  self.assertEqual(c['comparison'],'MATCH');self.assertFalse(c['same_runtime']);self.assertFalse(c['same_request_id']);self.assertEqual(c['right_evidence_class'],'FIXTURE');self.assertFalse(c['authenticity_proven']);self.assertFalse(c['provider_reexecuted'])
 def test_pin_and_inputs_and_non_success(self):
  from evidence_manifest import compare_results
  a,b=self.raw(),self.raw([2,4]);ah=self.a.append(a,'runtime');bh=self.b.append(b,'external_import');am=self.a.export(ah);bm=self.b.export(bh)
  self.assertEqual(compare_results(am,ah,a['request_id'],bm,bh,b['request_id'])['comparison'],'NOT_COMPARABLE')
  with self.assertRaises(Refused):compare_results(am,'0'*64,a['request_id'],bm,bh,b['request_id'])
  r=Executor().run('math.summary',{'values':[1,3]},'plan');h=self.b.append(r,'fixture',bh)
  self.assertEqual(compare_results(am,ah,a['request_id'],self.b.export(h),h,r['request_id'])['comparison'],'NOT_COMPARABLE')
 def test_same_input_different_result_and_duplicate_request_id(self):
  from evidence_manifest import compare_results
  a=self.raw();b=json.loads(json.dumps(a));b['result']['mean']=999;b['result_sha256']=digest(b['result']);ah=self.a.append(a,'runtime');bh=self.b.append(b,'external_import')
  c=compare_results(self.a.export(ah),ah,a['request_id'],self.b.export(bh),bh,b['request_id']);self.assertEqual(c['comparison'],'DIFFERENT');self.assertTrue(c['same_request_id']);self.assertFalse(c['independent_replay_proven'])
 def test_real_stdio_refuses_runtime_drift_between_calls(self):
  tmp=self.root/'source';shutil.copytree(self.source,tmp,ignore=shutil.ignore_patterns('__pycache__'));(self.root/'worker').mkdir();
  for f in self.source.parent.glob('worker/*-pins.json'):shutil.copyfile(f,self.root/'worker'/f.name)
  path=self.root/'drift.json';p=subprocess.Popen([sys.executable,'-u','evidence_stdio.py','--evidence-log',str(path)],cwd=tmp,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  def call(i):
   req={'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'math.summary','arguments':{'values':[1,3]},'mode':'execute'}}};p.stdin.write(json.dumps(req)+'\n');p.stdin.flush();return json.loads(p.stdout.readline())
  try:
   first=json.loads(call(1)['result']['content'][0]['text']);self.assertEqual(first['evidence_status'],'RECORDED');prior=path.read_bytes();
   with (tmp/'evidence_manifest.py').open('a') as f:f.write('\n# synthetic source drift\n')
   self.assertEqual(call(2)['error']['code'],-32001);self.assertEqual(path.read_bytes(),prior)
  finally:
   p.stdin.close();p.wait(timeout=10);p.stdout.close();p.stderr.close()
 def test_post_dispatch_source_drift_does_not_record_or_reexecute(self):
  from unittest.mock import patch
  from io import StringIO, BytesIO, TextIOWrapper
  import evidence_stdio
  req={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'route':'math.summary','arguments':{'values':[1,3]},'mode':'execute'}}}
  path=self.root/'post.json';answer=StringIO();changed=json.loads(json.dumps(self.identity));changed['files']['execution-bridge/pocket_executor.py']='2'*64;changed['sha256']=digest(changed['files'])
  with patch.object(evidence_stdio,'runtime_identity',side_effect=[self.identity,self.identity,changed]), patch.object(sys,'argv',['evidence_stdio.py','--evidence-log',str(path)]),patch.object(sys,'stdin',TextIOWrapper(BytesIO((json.dumps(req)+'\n').encode()),encoding='utf-8')),patch.object(sys,'stdout',answer),patch.object(evidence_stdio.mcp_stdio,'reply',wraps=evidence_stdio.mcp_stdio.reply) as invoke:
   evidence_stdio.main();self.assertEqual(invoke.call_count,1)
  r=json.loads(json.loads(answer.getvalue())['result']['content'][0]['text']);self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['evidence_status'],'JOURNAL_FAILED_DO_NOT_REEXECUTE');self.assertFalse(path.exists())
 def test_compare_cli_both_pins_mandatory_and_read_only(self):
  a,b=self.raw(),self.raw();ah=self.a.append(a,'runtime');bh=self.b.append(b,'fixture');before=(self.a.path.read_bytes(),self.b.path.read_bytes())
  args=[sys.executable,'evidence_manifest.py','compare',str(self.a.path),'--expected-head',ah,'--request-id',a['request_id'],'--other-manifest',str(self.b.path),'--other-head',bh,'--other-request-id',b['request_id']]
  r=subprocess.run(args,cwd=self.source,capture_output=True,text=True,check=True,timeout=10);self.assertEqual(json.loads(r.stdout)['comparison'],'MATCH')
  args[args.index('--other-head')+1]='0'*64;r=subprocess.run(args,cwd=self.source,capture_output=True,text=True,timeout=10);self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['status'],'REFUSED');self.assertEqual(before,(self.a.path.read_bytes(),self.b.path.read_bytes()))
if __name__=='__main__':unittest.main()
