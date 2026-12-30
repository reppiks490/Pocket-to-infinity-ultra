import json,tempfile,unittest,subprocess,sys
from pathlib import Path
from pocket_executor import Executor,Refused,digest
from evidence_manifest import EvidenceLedger,runtime_identity,verify_manifest,project
from workflow import run_workflow
STEPS=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[4,6]},'when':{'$ref':'a','path':'/mean','equals':99}},{'id':'c','route':'math.summary','arguments':{'values':[{'$ref':'b','path':'/mean'}]}}]
class WorkflowReceiptTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'ledger.json';self.e=Executor(lambda *x:self.fail('network attempted'));self.l=EvidenceLedger(self.p,runtime_identity(Path(__file__).parent))
 def tearDown(self):self.tmp.cleanup()
 def test_paused_resume_and_skip_preserved(self):
  first=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1});self.assertEqual(first['status'],'WORKFLOW_PAUSED');h=self.l.append(first,'runtime');r=self.l.read(h)['entries'][0]['receipt'];self.assertEqual(r['evidence_class'],'PAUSED_WORKFLOW_RECEIPT');self.assertEqual(r['pending'],['b','c']);self.assertEqual(r['replayed_steps'],0);self.assertEqual(r['checkpoint_sha256'],first['checkpoint']['checkpoint_sha256']);
  later=run_workflow(self.e,STEPS,'execute',{'checkpoint':first['checkpoint']});self.assertEqual(later['status'],'WORKFLOW_EXECUTED');h2=self.l.append(later,'runtime',h);r=self.l.read(h2)['entries'][1]['receipt'];self.assertEqual(r['pending'],[]);self.assertEqual(r['replayed_steps'],1);self.assertEqual([x['status'] for x in r['steps']],['EXECUTED','BRANCH_SKIPPED','DEPENDENCY_SKIPPED']);self.assertNotIn('result',r)
 def test_cancel_is_not_execution(self):
  raw=run_workflow(self.e,STEPS,'execute',{'cancel':True});h=self.l.append(raw,'runtime');r=self.l.read(h)['entries'][0]['receipt'];self.assertEqual(r['status'],'WORKFLOW_CANCELLED');self.assertEqual(r['evidence_class'],'NO_SUCCESS_RECEIPT');self.assertFalse(r['attempted']);self.assertNotIn('result_sha256',r);self.assertEqual(r['pending'],['a','b','c'])
 def test_checkpoint_tamper_recomputed_hash_refused(self):
  raw=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1});raw['checkpoint']['completed'][0]['result_sha256']='0'*64;raw['checkpoint']['checkpoint_sha256']=digest({k:v for k,v in raw['checkpoint'].items() if k!='checkpoint_sha256'})
  with self.assertRaises(Refused):self.l.append(raw,'runtime')
  self.assertFalse(self.p.exists())
 def test_stdio_real_pause_cancel_resume(self):
  def req(i,controls):return {'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':'pocket_execute','arguments':{'steps':STEPS,'mode':'execute','controls':controls}}}
  root=Path(__file__).parent
  first=subprocess.run([sys.executable,'evidence_stdio.py','--evidence-log',str(self.p)],cwd=root,input=json.dumps(req(1,{'max_new_steps':1}))+'\n',text=True,capture_output=True,check=True,timeout=15);out=json.loads(json.loads(first.stdout)['result']['content'][0]['text']);self.assertEqual(out['evidence_status'],'RECORDED');h=out['evidence_head_sha256']
  payload='\n'.join(map(json.dumps,[req(2,{'checkpoint':out['checkpoint']}),req(3,{'cancel':True})]))+'\n';second=subprocess.run([sys.executable,'evidence_stdio.py','--evidence-log',str(self.p),'--expected-head',h],cwd=root,input=payload,text=True,capture_output=True,check=True,timeout=15);rr=[json.loads(json.loads(x)['result']['content'][0]['text'])for x in second.stdout.splitlines()];self.assertEqual([x['evidence_status'] for x in rr],['RECORDED','RECORDED']);m=self.l.read(rr[-1]['evidence_head_sha256']);self.assertEqual([e['receipt']['status'] for e in m['entries']],['WORKFLOW_PAUSED','WORKFLOW_EXECUTED','WORKFLOW_CANCELLED'])
 def test_legacy_data_and_tampered_progress(self):
  import copy
  old=run_workflow(self.e,STEPS[:1],'execute');old.pop('pending');old.pop('replayed_steps');h=self.l.append(old,'runtime');m=self.l.read(h);self.assertEqual(m['entries'][0]['receipt']['status'],'WORKFLOW_EXECUTED')
  raw=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1})
  for key,value in [('pending',['a','c']),('replayed_steps',1),('pending',[])]:
   bad=copy.deepcopy(raw);bad[key]=value
   with self.assertRaises(Refused):self.l.append(bad,'runtime',h)
  bad=copy.deepcopy(raw);bad['steps'][0]['receipt']['paid_call_authorized']=True;bad['result_sha256']=digest(bad['steps'])
  with self.assertRaises(Refused):self.l.append(bad,'runtime',h)
  later=run_workflow(self.e,STEPS,'execute',{'checkpoint':raw['checkpoint']});bad=copy.deepcopy(later);bad['steps'][1]['receipt']['attempted']=True;bad['result_sha256']=digest(bad['steps'])
  with self.assertRaises(Refused):self.l.append(bad,'runtime',h)
  self.assertEqual(self.l.read(h),m)
 def test_paused_crash_actual_after_replace_requires_pin_review(self):
  from pocket_executor import Executor
  h=self.l.append(Executor().run('math.summary',{'values':[1,3]},'execute'),'runtime');root=Path(__file__).parent
  script="import os,sys,json;from pathlib import Path;from evidence_manifest import EvidenceLedger,runtime_identity;from pocket_executor import Executor;from workflow import run_workflow;EvidenceLedger(sys.argv[1],runtime_identity(Path.cwd())).append(run_workflow(Executor(),json.loads(sys.argv[2]),'execute',{'max_new_steps':1}),'runtime',expected_head=sys.argv[3],after_replace=lambda:os._exit(24))"
  p=subprocess.run([sys.executable,'-c',script,str(self.p),json.dumps(STEPS),h],cwd=root,timeout=10);self.assertEqual(p.returncode,24);recovery=self.l.recovery_status(h);self.assertTrue(recovery['appended_tail']);self.assertTrue(recovery['lock_present']);self.assertFalse(recovery['lock_removed'])
  with self.assertRaises(Refused):self.l.export(h)
  observed=self.l.export(recovery['candidate_head']);self.assertEqual(observed['entries'][-1]['receipt']['evidence_class'],'PAUSED_WORKFLOW_RECEIPT');self.assertTrue(self.l.lock.exists())
if __name__=='__main__':unittest.main()
