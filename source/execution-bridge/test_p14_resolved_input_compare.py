"""Comparison distinguishes output equality from resolved-step evidence."""
import tempfile,unittest,copy
from pathlib import Path
from pocket_executor import Executor,digest
from workflow import run_workflow
from evidence_manifest import EvidenceLedger,runtime_identity,compare_results,verify_manifest
STEPS=[{'id':'value','route':'math.quantile','arguments':{'values':[1,2,3],'q':.5}},{'id':'later','route':'math.summary','arguments':{'values':[{'$ref':'value','path':'/quantile'},4]}}]
class ResolvedInputCompare(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.identity=runtime_identity(Path(__file__).parent);self.e=Executor(lambda *x:self.fail('network'))
 def tearDown(self):self.tmp.cleanup()
 def actual(self):return run_workflow(self.e,STEPS,'execute')
 def compare(self,a,b):
  left=EvidenceLedger(self.root/'a',self.identity);right=EvidenceLedger(self.root/'b',self.identity)
  h=left.append(a,'fixture');j=right.append(b,'fixture');l=left.export(h);r=right.export(j)
  self.assertFalse(verify_manifest(l,h)['authenticity_proven']);self.assertFalse(verify_manifest(r,j)['authenticity_proven'])
  return compare_results(l,h,a['request_id'],r,j,b['request_id'])
 def test_actual_equal(self):
  c=self.compare(self.actual(),self.actual());self.assertEqual(c['comparison'],'MATCH');self.assertEqual(c['step_input_comparison'],'MATCH');self.assertEqual(c['compared_step_input_count'],2);self.assertEqual(c['step_result_comparison'],'MATCH')
 def test_equal_outputs_distinct_observed_inputs(self):
  a=self.actual();b=self.actual()
  # Both quantile invocations are actual independent local calls that happen to
  # yield identical output. The substituted digest models inconsistent capture;
  # it is not representation of a genuinely identical workflow invocation.
  alt=self.e.run('math.quantile',{'values':[0,2,8],'q':.5},'execute')
  self.assertEqual(alt['result_sha256'],b['steps'][0]['receipt']['result_sha256'])
  self.assertNotEqual(alt['input_sha256'],b['steps'][0]['receipt']['input_sha256'])
  b['steps'][0]['receipt']['input_sha256']=alt['input_sha256'];b['result_sha256']=digest(b['steps'])
  c=self.compare(a,b);self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['step_result_comparison'],'MATCH');self.assertEqual(c['step_input_comparison'],'DIFFERENT');self.assertEqual(c['differing_step_input_ids'],['value']);self.assertEqual(c['coverage'],'COMPLETE')
 def test_legacy_missing_input_retained_but_not_equated(self):
  a=self.actual();b=self.actual();b['steps'][1]['receipt'].pop('input_sha256');b['result_sha256']=digest(b['steps'])
  c=self.compare(a,b);self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['step_result_comparison'],'MATCH');self.assertEqual(c['step_input_comparison'],'NOT_COMPARABLE');self.assertEqual(c['missing_step_input_ids'],['later']);self.assertEqual(c['compared_step_input_count'],1)
 def test_missing_route_label_is_not_input_comparability(self):
  a=self.actual();b=self.actual();b["steps"][1]["receipt"].pop("route");b["result_sha256"]=digest(b["steps"])
  c=self.compare(a,b);self.assertEqual(c["comparison"],"NOT_COMPARABLE");self.assertEqual(c["step_input_comparison"],"NOT_COMPARABLE");self.assertEqual(c["missing_step_input_ids"],["later"])
 def test_same_inputs_different_result_retains_observed_difference(self):
  a=self.actual();b=self.actual();x=b['steps'][0]['receipt'];x['result']['quantile']=99;x['result_sha256']=digest(x['result']);b['result_sha256']=digest(b['steps'])
  c=self.compare(a,b);self.assertEqual(c['comparison'],'DIFFERENT');self.assertEqual(c['step_result_comparison'],'DIFFERENT');self.assertEqual(c['step_input_comparison'],'MATCH');self.assertFalse(c['independent_replay_proven'])
 def test_partial_no_complete_comparison(self):
  a=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1});b=run_workflow(self.e,STEPS,'execute',{'max_new_steps':1})
  c=self.compare(a,b);self.assertEqual(c['comparison'],'NOT_COMPARABLE');self.assertEqual(c['step_input_comparison'],'MATCH');self.assertEqual(c['compared_step_input_count'],1)
if __name__=='__main__':unittest.main()
