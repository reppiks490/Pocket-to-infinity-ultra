import unittest
from routing import recommendation
from pocket_executor import Executor
from workflow import run_workflow
def opt(route,args,public=False):return {'route_arguments':args,'allow_public':public}
MATRIX=[
 ('math.quantile',opt('math.quantile',{'values':[1,3],'q':2}),'NEEDS_INPUT',['q']),
 ('math.quantile',opt('math.quantile',{'values':[],'q':0}),'NEEDS_INPUT',['values']),
 ('math.quantile',opt('math.quantile',{'values':[1,3],'q':1}),'MATCH_READY',[]),
 ('math.returns',opt('math.returns',{'values':[1,3],'kind':'invalid'}),'NEEDS_INPUT',['kind']),
 ('text.lines',opt('text.lines',{'text':'x','start':1,'limit':101}),'NEEDS_INPUT',['limit']),
 ('text.lines',opt('text.lines',{'text':'x','start':0,'limit':1}),'NEEDS_INPUT',['start']),
 ('usgs.earthquake_query',opt('usgs.earthquake_query',{'start':'2024-01-01','end':'2024-01-02','limit':21},True),'NEEDS_INPUT',['limit']),
 ('usgs.earthquake_query',opt('usgs.earthquake_query',{'start':'2024-01-01','end':'2024-01-02'},True),'MATCH_READY',[]),
 ('npm.latest',opt('npm.latest',{'package':'x'*181},True),'NEEDS_INPUT',['package']),
 ('npm.latest',opt('npm.latest',{'package':'zod'},False),'PUBLIC_READ_NOT_SELECTED',[]),
 ('math.quantile',opt('math.quantile',{'values':[1,3],'q':'1'}),'NEEDS_INPUT',[]),
]
def workflow(q):
 return {'workflow_intents':[{'id':'a','intent':'math.normalize','arguments':{'values':[1,3,5]}},{'id':'b','intent':'math.quantile','arguments':{'values':{'$ref':'a','path':'/values'},'q':q}}]}
class RoutingV6(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def test_hints(self):
  for q,o,status,fields in MATRIX:
   with self.subTest(q=q,o=o):
    r=recommendation(self.e,q,o);self.assertEqual(r['status'],status);h=r['candidates'][0]['argument_hints'];self.assertEqual(sorted(set(x['field'] for x in h['constraint_mismatches'])),fields)
 def test_known_bad_literal_not_deferred(self):
  r=recommendation(self.e,'Local workflow',workflow(2));self.assertEqual(r['status'],'INTENT_WORKFLOW_NEEDS_INPUT');self.assertEqual(r['diagnostics'][1]['constraint_mismatches'],[{'field':'q','rule':'maximum'}])
 def test_valid_reference(self):
  r=recommendation(self.e,'Local workflow',workflow(.5));self.assertEqual(r['status'],'INTENT_WORKFLOW_PLANNED');self.assertEqual(run_workflow(self.e,r['steps'],'execute')['steps'][1]['receipt']['result']['quantile'],.5)
 def test_default_is_hint_not_argument_injection(self):
  r=recommendation(self.e,'usgs.earthquake_query',{'allow_public':True,'route_arguments':{'start':'2024-01-01','end':'2024-01-02'}});h=r['candidates'][0]['argument_hints'];f=next(x for x in h['fields'] if x['name']=='limit');self.assertEqual(f['constraints']['default'],5);self.assertFalse(f['required'])
if __name__=='__main__':unittest.main()
