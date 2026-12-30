import unittest,hashlib
from pocket_executor import Executor
from workflow import run_workflow
def fixture(n=505):
 key='😀'*n
 path='/value/'+key
 steps=[{'id':'p','route':'data.json_pointer','arguments':{'value':{key:'research metadata'},'pointer':''}},{'id':'h','route':'math.sha256','arguments':{'text':{'$ref':'p','path':path}}},{'id':'m','route':'text.metrics','arguments':{'text':{'$ref':'p','path':path}}}]
 outputs=[{'name':'text','step':'p','path':path},{'name':'digest','step':'h','path':'/sha256'},{'name':'words','step':'m','path':'/words'}]
 return steps,outputs
def project(r):
 return {'status':r['status'],'outputs':r.get('outputs'),'steps':[{'id':x['id'],'status':x['receipt']['status']} for x in r.get('steps',[])],'pending':r.get('pending')}
class UnicodeWorkflow(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network forbidden'))
 def test_boundary(self):
  s,o=fixture()
  p=run_workflow(self.e,s,'plan',{'outputs':o});self.assertEqual(p['status'],'WORKFLOW_PLANNED')
  r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual(r['status'],'WORKFLOW_EXECUTED')
  self.assertEqual([x['value'] for x in r['outputs']],['research metadata',hashlib.sha256(b'research metadata').hexdigest(),2])
  pause=run_workflow(self.e,s,'execute',{'max_new_steps':1,'outputs':o});self.assertEqual(pause['status'],'WORKFLOW_PAUSED')
  self.assertEqual([x['status'] for x in pause['outputs']],['AVAILABLE','PENDING','PENDING'])
  resume=run_workflow(self.e,s,'execute',{'checkpoint':pause['checkpoint'],'outputs':o});self.assertEqual(project(resume),project(r))
 def test_refusal_and_partial(self):
  s,o=fixture(506)
  for mode in ('plan','execute'):
   r=run_workflow(self.e,s,mode,{'outputs':o});self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
  s,o=fixture();s[0]['arguments']['value']={}
  r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual(r['status'],'WORKFLOW_PARTIAL')
  self.assertEqual([x['status'] for x in r['outputs']],['REFERENCE_FAILED','STEP_UNAVAILABLE','STEP_UNAVAILABLE'])
 def test_direct_pointer(self):
  for n in (255,511):
   k='😀'*n;r=self.e.run('data.json_pointer',{'value':{k:3},'pointer':'/'+k},'execute');self.assertEqual(r['result'],{'value':3})
  k='😀'*512;r=self.e.run('data.json_pointer',{'value':{k:3},'pointer':'/'+k},'execute');self.assertEqual(r['status'],'REFUSED')
if __name__=='__main__':unittest.main()
