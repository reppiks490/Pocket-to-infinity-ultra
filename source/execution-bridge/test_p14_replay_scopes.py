import tempfile,unittest,json,hashlib
from pathlib import Path
from pocket_executor import Executor,Refused,digest,canonical
from evidence_manifest import EvidenceLedger,runtime_identity
from workflow import run_workflow
class ReplayScopes(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.l=EvidenceLedger(Path(self.t.name)/'ledger',runtime_identity(Path(__file__).parent));self.e=Executor(lambda *x:self.fail('network'))
 def tearDown(self):self.t.cleanup()
 def test_step_result_not_envelope(self):
  from evidence_manifest import replay_step_result
  w=run_workflow(self.e,[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[4,5]}}],'execute');h=self.l.append(w,'runtime');m=self.l.export(h)
  r=replay_step_result(m,h,w['request_id'],'a',w['steps'][0]['receipt']['result']);self.assertTrue(r['hash_matches']);self.assertFalse(r['authenticity_proven']);self.assertEqual(r['comparison_basis'],'EXACT_STEP_RESULT_DIGEST')
  self.assertFalse(replay_step_result(m,h,w['request_id'],'a',{'tampered':True})['hash_matches'])
  with self.assertRaises(Refused):replay_step_result(m,h,w['request_id'],'missing',{})
 def test_skipped_and_paused_step_boundary(self):
  from evidence_manifest import replay_step_result
  steps=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[4,5]},'when':{'$ref':'a','path':'/mean','equals':99}}]
  w=run_workflow(self.e,steps,'execute',{'max_new_steps':1});h=self.l.append(w,'runtime');m=self.l.export(h)
  r=replay_step_result(m,h,w['request_id'],'a',w['steps'][0]['receipt']['result']);self.assertEqual(r['coverage'],'PARTIAL_WORKFLOW');self.assertTrue(r['hash_matches'])
  with self.assertRaises(Refused):replay_step_result(m,h,w['request_id'],'b',{})
  later=run_workflow(self.e,steps,'execute',{'checkpoint':w['checkpoint']});j=self.l.append(later,'runtime',h)
  with self.assertRaises(Refused):replay_step_result(self.l.export(j),j,later['request_id'],'b',{})
 def test_cross_runtime_safe_integer_normalization(self):
  from evidence_manifest import compare_worker_local
  a=self.e.run('math.summary',{'values':[1,3]},'execute');h=self.l.append(a,'runtime');m=self.l.export(h)
  w={'request_id':'worker-fixture','route':a['route'],'status':'EXECUTED','attempted':True,'evidence_grade':'bundled_or_local_compute','input_sha256':a['input_sha256'],'result':{k:int(v) for k,v in a['result'].items()},'production_write_authorized':False,'paid_call_authorized':False,'trading_authorized':False}
  w['result_sha256']=digest(w['result']);raw=canonical(w);pin=hashlib.sha256(raw).hexdigest()
  r=compare_worker_local(m,h,a['request_id'],a['result'],raw,pin);self.assertEqual(r['comparison'],'MATCH');self.assertFalse(r['authenticity_proven']);self.assertFalse(r['independent_replay_proven'])
  with self.assertRaises(Refused):compare_worker_local(m,h,a['request_id'],a['result'],raw,'0'*64)
  with self.assertRaises(Refused):compare_worker_local(m,h,a['request_id'],{'bad':1},raw,pin)
  changed={**w,'result':{**w['result'],'mean':7}};raw_changed=canonical(changed)
  with self.assertRaises(Refused):compare_worker_local(m,h,a['request_id'],a['result'],raw_changed,hashlib.sha256(raw_changed).hexdigest())
  for patch in [{'evidence_grade':'observed_public_rest'},{'paid_call_authorized':True},{'request_id':None}]:
   bad=canonical({**w,**patch})
   with self.assertRaises(Refused):compare_worker_local(m,h,a['request_id'],a['result'],bad,hashlib.sha256(bad).hexdigest())
  diff=canonical({**w,'input_sha256':'a'*64});self.assertEqual(compare_worker_local(m,h,a['request_id'],a['result'],diff,hashlib.sha256(diff).hexdigest())['comparison'],'NOT_COMPARABLE')
 def test_cross_runtime_fractional_scope_refuses(self):
  from evidence_manifest import compare_worker_local
  a=self.e.run('math.summary',{'values':[1,2]},'execute');h=self.l.append(a,'runtime');m=self.l.export(h)
  w={'request_id':'worker-fixture','route':a['route'],'status':'EXECUTED','attempted':True,'evidence_grade':'bundled_or_local_compute','input_sha256':a['input_sha256'],'result':a['result'],'production_write_authorized':False,'paid_call_authorized':False,'trading_authorized':False,'result_sha256':a['result_sha256']};raw=canonical(w)
  with self.assertRaises(Refused):compare_worker_local(m,h,a['request_id'],a['result'],raw,hashlib.sha256(raw).hexdigest())
if __name__=='__main__':unittest.main()
