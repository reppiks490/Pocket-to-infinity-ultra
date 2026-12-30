"""Independent pinned delivered-value replay; no upstream calls."""
import tempfile,unittest,json,subprocess,sys,copy
from pathlib import Path
from pocket_executor import Executor,Refused
from workflow import run_workflow
from evidence_manifest import EvidenceLedger,runtime_identity,replay_result
STEPS=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[{'$ref':'a','path':'/mean'},4]}}]
class BatchReplay(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.path=self.root/'ledger';self.l=EvidenceLedger(self.path,runtime_identity(Path(__file__).parent));self.e=Executor(lambda *x:self.fail('network'))
 def tearDown(self):self.tmp.cleanup()
 def capture(self,steps=STEPS,opts=None,legacy=False):
  w=run_workflow(self.e,steps,'execute',opts)
  if legacy:w.pop('pending');w.pop('replayed_steps')
  h=self.l.append(w,'fixture');m=self.l.export(h)
  values=[{'id':x['id'],'value':x['receipt']['result']} for x in w['steps'] if x['receipt']['status']=='EXECUTED']
  return w,h,m,values
 def batch(self,w,h,m,values):
  from evidence_manifest import replay_workflow_results
  return replay_workflow_results(m,h,w['request_id'],values)
 def test_envelope_match_labeled(self):
  w,h,m,values=self.capture();r=replay_result(m,h,w['request_id'],w['steps']);self.assertTrue(r['hash_matches']);self.assertEqual(r['comparison_basis'],'EXACT_WORKFLOW_RECEIPT_ENVELOPE_DIGEST');self.assertEqual(r['coverage'],'COMPLETE_WORKFLOW');self.assertFalse(r['result_values_replayed'])
  self.assertFalse(replay_result(m,h,w['request_id'],values)['hash_matches'])
 def test_complete_match_and_cli(self):
  w,h,m,values=self.capture();r=self.batch(w,h,m,values);self.assertEqual(r['comparison'],'COMPLETE_RESULT_MATCH');self.assertEqual(r['compared_step_count'],2);self.assertTrue(r['complete_delivered_values_match']);self.assertFalse(r['provider_reexecuted']);self.assertFalse(r['authenticity_proven']);self.assertFalse(r['independent_replay_proven'])
  p=self.root/'values.json';p.write_text(json.dumps(values));args=[sys.executable,str(Path(__file__).with_name('evidence_manifest.py')),'replay-workflow',str(self.path),'--expected-head',h,'--request-id',w['request_id'],'--result-json',str(p)]
  result=subprocess.run(args,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(json.loads(result.stdout),r)
  p.write_text(json.dumps(values[:1]));result=subprocess.run(args,capture_output=True,text=True);self.assertEqual(result.returncode,1);self.assertEqual(json.loads(result.stdout)['comparison'],'NOT_COMPARABLE')
 def test_missing_extra_reordered_and_wrong_value(self):
  w,h,m,values=self.capture()
  for x,comp,missing,extra in [(values[:1],'NOT_COMPARABLE',['b'],[]),(values+[{'id':'c','value':1}],'NOT_COMPARABLE',[],['c']),(list(reversed(values)),'NOT_COMPARABLE',[],[]),([{**values[0],'value':{'unmatched':0}},values[1]],'DIFFERENT',[],[])]:
   with self.subTest(comp=comp,x=x):
    r=self.batch(w,h,m,x);self.assertEqual(r['comparison'],comp);self.assertEqual(r['missing_step_ids'],missing);self.assertEqual(r['unexpected_step_ids'],extra);self.assertFalse(r['complete_delivered_values_match'])
  self.assertFalse(self.batch(w,h,m,list(reversed(values)))['ordered_identity_match'])
 def test_partial_and_skipped(self):
  w,h,m,values=self.capture(opts={'max_new_steps':1});r=self.batch(w,h,m,values);self.assertEqual(r['comparison'],'PARTIAL_RESULT_MATCH');self.assertEqual(r['coverage'],'PARTIAL_WORKFLOW');self.assertFalse(r['complete_delivered_values_match']);self.assertEqual(r['pending_step_ids'],['b'])
 def test_complete_skip_not_misrepresented(self):
  steps=copy.deepcopy(STEPS);steps[1]['when']={'$ref':'a','path':'/mean','equals':99}
  w,h,m,values=self.capture(steps);r=self.batch(w,h,m,values);self.assertEqual(r['comparison'],'COMPLETE_RESULT_MATCH');self.assertEqual(r['delivered_step_ids'],['a']);self.assertEqual(r['non_delivered_steps'],[{'id':'b','status':'BRANCH_SKIPPED'}])
  r=self.batch(w,h,m,values+[{'id':'b','value':None}]);self.assertEqual(r['comparison'],'NOT_COMPARABLE');self.assertEqual(r['unexpected_step_ids'],['b'])
 def test_failed_workflow_preserves_missing_result(self):
  steps=copy.deepcopy(STEPS);steps[1]["arguments"]["values"]=[{"$ref":"a","path":"/absent"}]
  w,h,m,values=self.capture(steps);self.assertEqual(w["status"],"WORKFLOW_PARTIAL");r=self.batch(w,h,m,values);self.assertEqual(r["comparison"],"PARTIAL_RESULT_MATCH");self.assertEqual(r["non_delivered_steps"],[{"id":"b","status":"REFERENCE_FAILED"}]);self.assertFalse(r["complete_delivered_values_match"])
 def test_legacy_and_negative_bounds(self):
  w,h,m,values=self.capture(legacy=True);r=self.batch(w,h,m,values);self.assertEqual(r['comparison'],'PARTIAL_RESULT_MATCH');self.assertEqual(r['coverage'],'UNKNOWN_PROGRESS');self.assertFalse(r['complete_delivered_values_match']);self.assertIsNone(r['pending_step_ids'])
  for x in ([values[0],values[0]],{'a':values[0]['value']},[{'id':'a','value':1,'route':'x'}],[{'id':'a'}]):
   with self.subTest(x=x),self.assertRaises(Refused):self.batch(w,h,m,x)
  with self.assertRaises(Refused):self.batch(w,'0'*64,m,values)
 def test_direct_receipt_not_workflow(self):
  raw=self.e.run('math.summary',{'values':[1,3]},'execute');h=self.l.append(raw,'runtime');m=self.l.export(h)
  r=replay_result(m,h,raw['request_id'],raw['result']);self.assertEqual(r['comparison_basis'],'EXACT_DIRECT_RESULT_DIGEST');self.assertTrue(r['hash_matches'])
  with self.assertRaises(Refused):self.batch(raw,h,m,[])
if __name__=='__main__':unittest.main()
