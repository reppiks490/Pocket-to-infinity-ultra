import unittest
from pocket_executor import Executor
from workflow import run_workflow
def ref(i,p):return {'$ref':i,'path':p}
def guard(i,p,v):return {**ref(i,p),'equals':v}
STEPS=[
 {'id':'seed','route':'math.summary','arguments':{'values':[1,3]}},
 {'id':'broken','route':'math.sha256','arguments':{'text':ref('seed','/missing')}},
 {'id':'skip_source','route':'math.sha256','arguments':{'text':'unused'},'when':guard('seed','/mean',99)},
 {'id':'false_failed_data','route':'math.summary','arguments':{'values':[ref('broken','/bytes')]},'when':guard('seed','/mean',99)},
 {'id':'false_skipped_data','route':'math.summary','arguments':{'values':[ref('skip_source','/bytes')]},'when':guard('seed','/mean',99)},
 {'id':'true_failed_data','route':'math.summary','arguments':{'values':[ref('broken','/bytes')]},'when':guard('seed','/mean',2)},
 {'id':'true_skipped_data','route':'math.summary','arguments':{'values':[ref('skip_source','/bytes')]},'when':guard('seed','/mean',2)},
 {'id':'failed_guard','route':'math.summary','arguments':{'values':[ref('seed','/mean')]},'when':guard('broken','/bytes',1)},
 {'id':'skipped_guard','route':'math.summary','arguments':{'values':[ref('seed','/mean')]},'when':guard('skip_source','/bytes',1)},
 {'id':'independent','route':'text.metrics','arguments':{'text':'safe path'}},
 {'id':'true_valid','route':'math.quantile','arguments':{'values':[ref('seed','/mean'),ref('independent','/words')],'q':.5},'when':guard('seed','/mean',2)}
]
EXPECTED={'seed':'EXECUTED','broken':'REFERENCE_FAILED','skip_source':'BRANCH_SKIPPED','false_failed_data':'BRANCH_SKIPPED','false_skipped_data':'BRANCH_SKIPPED','true_failed_data':'DEPENDENCY_FAILED','true_skipped_data':'DEPENDENCY_SKIPPED','failed_guard':'DEPENDENCY_FAILED','skipped_guard':'DEPENDENCY_SKIPPED','independent':'EXECUTED','true_valid':'EXECUTED'}
class P15f(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def test_guard_priority(self):
  p=run_workflow(self.e,STEPS,'plan');self.assertEqual(p['status'],'WORKFLOW_PLANNED');self.assertFalse(p['attempted'])
  r=run_workflow(self.e,STEPS,'execute');self.assertEqual(r['status'],'WORKFLOW_PARTIAL');by={x['id']:x['receipt'] for x in r['steps']}
  self.assertEqual({k:v['status'] for k,v in by.items()},EXPECTED)
  self.assertEqual(by['true_valid']['result']['quantile'],2)
  self.assertFalse(by['false_failed_data']['attempted']);self.assertFalse(by['false_skipped_data']['attempted'])
  self.assertNotIn('checkpoint',r)
 def test_guard_failure_not_masked(self):
  s=[STEPS[0],STEPS[1],{'id':'bad_guard','route':'math.sha256','arguments':{'text':'safe'},'when':guard('broken','/missing',False)}]
  r=run_workflow(self.e,s,'execute');self.assertEqual(r['steps'][-1]['receipt']['status'],'DEPENDENCY_FAILED')
 def test_preflight_still_validates_false_branch(self):
  s=[STEPS[0],{'id':'invalid','route':'math.sha256','arguments':{'text':9},'when':guard('seed','/mean',99)}]
  r=run_workflow(self.e,s,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_pause_resume_and_cancel(self):
  p=run_workflow(self.e,STEPS,'execute',{'max_new_steps':2});self.assertEqual(p['status'],'WORKFLOW_PAUSED')
  r=run_workflow(self.e,STEPS,'execute',{'checkpoint':p['checkpoint']});self.assertEqual(r['status'],'WORKFLOW_PARTIAL');self.assertNotIn('checkpoint',r);self.assertEqual({x['id']:x['receipt']['status'] for x in r['steps']},EXPECTED)
  c=run_workflow(self.e,STEPS,'execute',{'cancel':True});self.assertEqual(c['status'],'WORKFLOW_CANCELLED');self.assertFalse(c['attempted'])
if __name__=='__main__':unittest.main()
