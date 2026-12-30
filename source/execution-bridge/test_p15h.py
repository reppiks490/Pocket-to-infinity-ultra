import unittest, json
from pocket_executor import Executor
from workflow import run_workflow
def make():
 rows=[{'k':1,'value':'x'*400} for _ in range(25)]
 join={'left':rows,'right':rows,'key':'k','kind':'inner'}
 return [{'id':'left','route':'data.join','arguments':join},{'id':'right','route':'data.join','arguments':join},{'id':'limited','route':'math.sha256','arguments':{'text':{'$ref':'left','path':'/rows/0/left/value'}}},{'id':'failed','route':'math.sha256','arguments':{'text':{'$ref':'right','path':'/rows/0/right/value'}}}]
def summarize(r):
 return {'status':r['status'],'steps':[{'id':s['id'],'status':s['receipt']['status'],'attempted':s['receipt'].get('attempted',False),'has_result':'result' in s['receipt'],'has_digest':'result_sha256' in s['receipt']} for s in r['steps']]}
class P15H(unittest.TestCase):
 def test_budget(self):
  calls=[];e=Executor(lambda *a:calls.append(a));r=run_workflow(e,make(),'execute');p=summarize(r)
  self.assertEqual(p['status'],'WORKFLOW_PARTIAL');self.assertEqual([x['status'] for x in p['steps']],['EXECUTED','WORKFLOW_RESULT_LIMIT','WORKFLOW_LIMIT','DEPENDENCY_FAILED']);self.assertEqual([x['attempted'] for x in p['steps']],[True,True,False,False]);self.assertEqual([x['has_result'] for x in p['steps']],[True,False,False,False]);self.assertEqual([x['has_digest'] for x in p['steps']],[True,True,False,False]);self.assertEqual(calls,[]);self.assertNotIn('checkpoint',r)
if __name__=='__main__':unittest.main()
