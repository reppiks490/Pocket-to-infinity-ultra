import unittest,hashlib
from pocket_executor import Executor
from workflow import run_workflow
SEPARATORS=['\t','\n','\r','\u0085','\xa0','\u1680','\u2000','\u2007','\u2028','\u2029','\u202f','\u205f','\u3000','\x1c','\x1d','\x1e','\x1f','\ufeff','\u200b']
def fixture(text='one\u0085two'):
 steps=[{'id':'metrics','route':'text.metrics','arguments':{'text':text}},{'id':'hash','route':'math.sha256','arguments':{'text':'two words'},'when':{'$ref':'metrics','path':'/words','equals':2}},{'id':'summary','route':'math.summary','arguments':{'values':[{'$ref':'metrics','path':'/words'},4]}}]
 outputs=[{'name':'words','step':'metrics','path':'/words'},{'name':'digest','step':'hash','path':'/sha256'},{'name':'mean','step':'summary','path':'/mean'}]
 return steps,outputs
def project(r):return {'status':r['status'],'outputs':r.get('outputs'),'steps':[{'id':x['id'],'status':x['receipt']['status']} for x in r.get('steps',[])],'pending':r.get('pending')}
class UnicodeWords(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network forbidden'))
 def test_words_oracle(self):
  for sep in SEPARATORS:
   for s in ('a'+sep+'b',sep,sep+'a'+sep):
    self.assertEqual(self.e.run('text.metrics',{'text':s},'execute')['result']['words'],len(s.split()))
 def test_branch_and_resume(self):
  s,o=fixture();r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual([x['value'] for x in r['outputs']],[2,hashlib.sha256(b'two words').hexdigest(),3])
  p=run_workflow(self.e,s,'execute',{'max_new_steps':1,'outputs':o});self.assertEqual(p['status'],'WORKFLOW_PAUSED')
  self.assertEqual(project(run_workflow(self.e,s,'execute',{'checkpoint':p['checkpoint'],'outputs':o})),project(r))
 def test_skip(self):
  s,o=fixture('one\ufefftwo');r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual(r['outputs'][1]['status'],'STEP_UNAVAILABLE');self.assertEqual(r['outputs'][1]['step_status'],'BRANCH_SKIPPED')
if __name__=='__main__':unittest.main()
