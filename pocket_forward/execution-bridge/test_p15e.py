import unittest
from pocket_executor import Executor
from workflow import run_workflow
def steps(n):
 return [
  {'id':'source','route':'data.json_pointer','arguments':{'value':{'payload':'é'*6000},'pointer':'/payload'}},
  {'id':'dedup','route':'data.deduplicate','arguments':{'items':[{'$ref':'source','path':'/value'}]*n}},
  {'id':'independent','route':'math.summary','arguments':{'values':[1,3]}},
  {'id':'dependent','route':'text.metrics','arguments':{'text':{'$ref':'dedup','path':'/items/0'}}}
 ]
def boundary(extra):
 return [{'id':'source','route':'data.json_pointer','arguments':{'value':{'payload':'x'*16375},'pointer':'/payload'}},{'id':'consumer','route':'data.deduplicate','arguments':{'items':[{'$ref':'source','path':'/value'},'y'*(16313+extra)]}}]
class P15e(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def test_expansion_limit_before_dispatch(self):
  s=steps(3);p=run_workflow(self.e,s,'plan');self.assertEqual(p['status'],'WORKFLOW_PLANNED')
  r=run_workflow(self.e,s,'execute');self.assertEqual(r['status'],'WORKFLOW_PARTIAL',r)
  by={x['id']:x['receipt'] for x in r['steps']}
  self.assertEqual(by['dedup']['status'],'WORKFLOW_LIMIT');self.assertFalse(by['dedup']['attempted'])
  self.assertEqual(by['dependent']['status'],'DEPENDENCY_FAILED');self.assertEqual(by['independent']['result']['mean'],2)
 def test_valid_below_bound(self):
  r=run_workflow(self.e,steps(2),'execute');self.assertEqual(r['status'],'WORKFLOW_EXECUTED',r)
  by={x['id']:x['receipt'] for x in r['steps']};self.assertEqual(by['dedup']['result']['removed'],1);self.assertEqual(by['dependent']['result']['bytes'],12000)
 def test_pause_resume_and_cancel(self):
  s=steps(3);p=run_workflow(self.e,s,'execute',{'max_new_steps':2});self.assertEqual(p['status'],'WORKFLOW_PAUSED')
  q=run_workflow(self.e,s,'execute',{'checkpoint':p['checkpoint']});self.assertEqual(q['status'],'WORKFLOW_PARTIAL');self.assertNotIn('checkpoint',q)
  c=run_workflow(self.e,s,'execute',{'cancel':True});self.assertEqual(c['status'],'WORKFLOW_CANCELLED');self.assertFalse(c['attempted'])
 def test_exact_utf8_boundary(self):
  from pocket_executor import canonical
  for extra in (0,1):
   self.assertEqual(len(canonical({'operation':'execute','route':'data.deduplicate','arguments':{'items':['x'*16375,'y'*(16313+extra)]}})),32768+extra)
   r=run_workflow(self.e,boundary(extra),'execute')
   self.assertEqual(r['steps'][1]['receipt']['status'],'WORKFLOW_LIMIT' if extra else 'EXECUTED')
if __name__=='__main__':unittest.main()
