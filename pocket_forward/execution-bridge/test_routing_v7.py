import unittest
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
V={'route_arguments':{'values':[1,3]}}
MATRIX=[
 ('route:math.summary',V,'MATCH_READY','math.summary'),
 ('route: MATH.SUMMARY',V,'MATCH_READY','math.summary'),
 ('route:math.summary',{},'NEEDS_INPUT',None),
 ('route:no_such.mean_median',V,'NO_MATCH',None),
 ('route:math.summary and percentile',V,'AMBIGUOUS',None),
 ('route:math.summary trailing',V,'REFUSED',None),
 ('route:',V,'REFUSED',None),
 ('catalog:Serena',{},'REFERENCE_LOOKUP_REQUIRED',None),
 ('catalog:skill:Serena',{'limit':3},'REFERENCE_LOOKUP_REQUIRED',None),
 ('catalog:tool:math.summary',{},'REFERENCE_LOOKUP_REQUIRED',None),
 ('catalog:badkind:Serena',{},'REFUSED',None),
 ('catalog:skill:',{},'REFUSED',None),
 ('catalog:Serena',V,'REFUSED',None),
 ('catalog:private repository',{},'OUT_OF_SCOPE',None),
 ('catalog:skill:undo without consent',{},'AMBIGUOUS',None),
 ('route:github.repository',{'route_arguments':{'repo':'octocat/Hello-World'}},'PUBLIC_READ_NOT_SELECTED',None),
 ('route:github.repository',{'allow_public':True,'route_arguments':{'repo':'octocat/Hello-World'}},'MATCH_READY','github.repository')
]
WORKFLOW={'workflow_intents':[{'id':'a','intent':'route:math.summary','arguments':{'values':[1,3]}},{'id':'b','intent':'route:math.quantile','arguments':{'values':[{'$ref':'a','path':'/mean'},4],'q':.5}}]}
class V7(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def test_matrix(self):
  for q,o,status,route in MATRIX:
   with self.subTest(q=q):
    r=recommendation(self.e,q,o);self.assertEqual((r['status'],r.get('selected')),(status,route));self.assertFalse(r['attempted'])
    if q.startswith('route:') and r['candidates']:self.assertEqual(len(r['candidates']),1)
    if status=='REFERENCE_LOOKUP_REQUIRED':
     self.assertFalse(r['reference_lookup']['existence_verified']);self.assertFalse(r['reference_lookup']['execution_binding_verified']);self.assertEqual(r['candidates'],[])
 def test_workflow(self):
  p=recommendation(self.e,'Local workflow',WORKFLOW);self.assertEqual(p['status'],'INTENT_WORKFLOW_PLANNED');self.assertEqual(run_workflow(self.e,p['steps'],'execute')['steps'][1]['receipt']['result']['quantile'],3)
 def test_catalog_not_workflow(self):
  q={'workflow_intents':[{'id':'a','intent':'catalog:skill:Serena','arguments':{}}]}
  r=recommendation(self.e,'Local workflow',q);self.assertEqual(r['status'],'INTENT_WORKFLOW_NEEDS_INPUT');self.assertEqual(r['steps'],[])
if __name__=='__main__':unittest.main()
