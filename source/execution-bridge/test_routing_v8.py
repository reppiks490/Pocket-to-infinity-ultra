import unittest
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
def opts(a):return {'route_arguments':a}
MATRIX=[
 ('route:graph.widest_path',opts({'nodes':3,'edges':[[0,1],[1,'bad',4]],'source':0,'sink':2}),'NEEDS_INPUT',[('/edges/0','minItems'),('/edges/1/1','type')]),
 ('route:graph.widest_path',opts({'nodes':3,'edges':[[0,1,3],[1,2,4]],'source':0,'sink':2}),'MATCH_READY',[]),
 ('route:math.summary',opts({'values':[1,'x',False]}),'NEEDS_INPUT',[('/values/1','type'),('/values/2','type')]),
 ('route:math.summary',opts({'values':[1,{'$ref':'prior','path':'/mean'}]}),'NEEDS_INPUT',[]),
 ('route:dev.patch_lines',opts({'source':['a'],'hunks':[{'start':0,'remove':['a']}]}),'NEEDS_INPUT',[('/hunks/0/insert','required')]),
 ('route:math.quantile',opts({'values':[1,3],'q':.5}),'MATCH_READY',[]),
]
WORKFLOW={'workflow_intents':[{'id':'a','intent':'route:math.summary','arguments':{'values':[1,3]}},{'id':'b','intent':'route:math.quantile','arguments':{'values':[{'$ref':'a','path':'/mean'},4],'q':.5}}]}
class V8(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def test_nested(self):
  for q,o,s,issues in MATRIX:
   with self.subTest(q=q,o=o):
    r=recommendation(self.e,q,o);self.assertEqual(r['status'],s)
    h=r['candidates'][0]['argument_hints']['schema_review'];self.assertEqual([(x['path'],x['rule']) for x in h['issues']],issues);self.assertFalse(h['authoritative'])
 def test_issue_cap(self):
  r=recommendation(self.e,'route:math.summary',opts({'values':['x']*100}));h=r['candidates'][0]['argument_hints']['schema_review'];self.assertEqual(len(h['issues']),24);self.assertTrue(h['truncated'])
 def test_workflow_reference(self):
  p=recommendation(self.e,'Local workflow',WORKFLOW);self.assertEqual(p['status'],'INTENT_WORKFLOW_PLANNED');self.assertEqual(run_workflow(self.e,p['steps'],'execute')['steps'][1]['receipt']['result']['quantile'],3)
if __name__=='__main__':unittest.main()
