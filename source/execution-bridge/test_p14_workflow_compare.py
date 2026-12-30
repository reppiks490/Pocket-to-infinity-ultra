import copy,json,tempfile,unittest
from pathlib import Path
from pocket_executor import Executor,Refused,digest
from evidence_manifest import EvidenceLedger,runtime_identity,compare_results
from workflow import run_workflow
STEPS=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.quantile','arguments':{'values':[{'$ref':'a','path':'/mean'},4],'q':.5}}]
class WorkflowCompare(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name);identity=runtime_identity(Path(__file__).parent)
  self.a=EvidenceLedger(root/'a',identity);self.b=EvidenceLedger(root/'b',identity);self.e=Executor(lambda *x:self.fail('network'))
 def tearDown(self):self.tmp.cleanup()
 def compare(self,a,b):
  h=self.a.append(a,'runtime');j=self.b.append(b,'fixture');return compare_results(self.a.export(h),h,a['request_id'],self.b.export(j),j,b['request_id'])
 def test_same_outputs_different_receipt_envelopes(self):
  a=run_workflow(self.e,STEPS,'execute');b=run_workflow(self.e,STEPS,'execute');self.assertNotEqual(a['result_sha256'],b['result_sha256'])
  c=self.compare(a,b);self.assertEqual(c['comparison'],'MATCH');self.assertEqual(c['comparison_basis'],'ORDERED_WORKFLOW_STEP_RESULTS');self.assertEqual(c['receipt_envelope_comparison'],'DIFFERENT');self.assertFalse(c['independent_replay_proven']);self.assertFalse(c['authenticity_proven']);self.assertEqual(c['right_evidence_class'],'FIXTURE')
 def test_different_step_result(self):
  a=run_workflow(self.e,STEPS,'execute');b=run_workflow(self.e,STEPS,'execute');x=b['steps'][1]['receipt'];x['result']['quantile']=999;x['result_sha256']=digest(x['result']);b['result_sha256']=digest(b['steps'])
  c=self.compare(a,b);self.assertEqual(c['comparison'],'DIFFERENT');self.assertEqual(c['differing_step_ids'],['b'])
 def test_completed_vs_resumed(self):
  a=run_workflow(self.e,STEPS,'execute');prior=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1});b=run_workflow(self.e,STEPS,'execute',{'checkpoint':prior['checkpoint']})
  c=self.compare(a,b);self.assertEqual(c['comparison'],'MATCH');self.assertEqual(c['coverage'],'COMPLETE');self.assertEqual(c['receipt_envelope_comparison'],'DIFFERENT')
 def test_partial_not_complete_match(self):
  a=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1});b=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1});c=self.compare(a,b)
  self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['coverage'],'INCOMPLETE_OR_UNKNOWN');self.assertEqual(c['step_result_comparison'],'MATCH')
 def test_legacy_coverage_not_promoted(self):
  a=run_workflow(self.e,STEPS,'execute');b=run_workflow(self.e,STEPS,'execute');a.pop('pending');a.pop('replayed_steps')
  c=self.compare(a,b);self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['step_result_comparison'],'NOT_COMPARABLE');self.assertEqual(c['receipt_envelope_comparison'],'DIFFERENT')
 def test_failed_workflow_only_partial_result_comparison(self):
  steps=copy.deepcopy(STEPS);steps[1]['arguments']['q']={'$ref':'a','path':'/count'}
  a=run_workflow(self.e,steps,'execute');b=run_workflow(self.e,steps,'execute');self.assertEqual(a['status'],'WORKFLOW_PARTIAL')
  c=self.compare(a,b);self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['step_result_comparison'],'MATCH');self.assertEqual(c['coverage'],'INCOMPLETE_OR_UNKNOWN')
 def test_different_inputs_not_comparable(self):
  a=run_workflow(self.e,STEPS,'execute');steps=copy.deepcopy(STEPS);steps[0]['arguments']['values']=[2,4];b=run_workflow(self.e,steps,'execute')
  c=self.compare(a,b);self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['step_result_comparison'],'NOT_COMPARABLE')
 def test_wrong_pin_refusal(self):
  a=run_workflow(self.e,STEPS,'execute');b=run_workflow(self.e,STEPS,'execute');h=self.a.append(a,'runtime');j=self.b.append(b,'fixture')
  with self.assertRaises(Refused):compare_results(self.a.export(h),'0'*64,a['request_id'],self.b.export(j),j,b['request_id'])
if __name__=='__main__':unittest.main()
