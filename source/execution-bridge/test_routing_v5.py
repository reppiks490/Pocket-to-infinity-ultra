import unittest
from routing import recommendation
from pocket_executor import Executor
from workflow import run_workflow
V={'route_arguments':{'values':[1,3]}}
REF={'route_arguments':{'value':{'x':{'$ref':'prior','path':'/mean'}},'pointer':'/x'}}
MATRIX=[
 ('Use math.summary or percentile',V,'AMBIGUOUS',None,None),
 ('Use math.summary versus percentile',V,'AMBIGUOUS',None,None),
 ('math.summary vs hash text',V,'AMBIGUOUS',None,None),
 ('math.summary rather than percentile',V,'AMBIGUOUS',None,None),
 ('math.summary instead of percentile',V,'AMBIGUOUS',None,None),
 ('math.summary except percentile',V,'AMBIGUOUS',None,None),
 ('Use math.summary but percentile',V,'AMBIGUOUS',None,None),
 ('Please do not use math.summary',V,'AMBIGUOUS',None,None),
 ('Use math.summary and math.summary',V,'MATCH_READY','math.summary','VALIDATED'),
 ('Use math.summary and mean median',V,'MATCH_READY','math.summary','VALIDATED'),
 ('Use math.summary and hash text',V,'AMBIGUOUS',None,None),
 ('math.summary then math.quantile',V,'AMBIGUOUS',None,None),
 ('math.no_such_route',V,'NO_MATCH',None,None),
 ('data.json_pointer',REF,'NEEDS_INPUT',None,'UNRESOLVED_REFERENCE'),
 ('data.json_pointer',{'route_arguments':{'value':{'x':1},'pointer':'/x'}},'MATCH_READY','data.json_pointer','VALIDATED'),
 ('math.summary',{'route_arguments':{'values':[{'$ref':'prior','path':'/x'}]}},'NEEDS_INPUT',None,'UNRESOLVED_REFERENCE'),
 ('github.repository',{'route_arguments':{'repo':'octocat/Hello-World'}},'PUBLIC_READ_NOT_SELECTED',None,'NOT_PROVIDED'),
 ('github.repository',{'allow_public':True,'route_arguments':{'repo':'octocat/Hello-World'}},'MATCH_READY','github.repository','VALIDATED')]
WORKFLOW={'workflow_intents':[{'id':'source','intent':'mean median','arguments':{'values':[1,3]}},{'id':'follow','intent':'percentile','arguments':{'values':[{'$ref':'source','path':'/mean'},4],'q':.5}},{'id':'hash','intent':'hash text','arguments':{'text':'local proof'}}]}
class RoutingV5(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def test_matrix(self):
  for q,o,s,r,state in MATRIX:
   with self.subTest(q=q):
    got=recommendation(self.e,q,o);self.assertEqual((got['status'],got.get('selected')),(s,r),got);self.assertFalse(got['attempted'])
    if state:self.assertEqual(got['candidates'][0]['arguments_state'],state)
 def test_workflow(self):
  p=recommendation(self.e,'Local source analysis',WORKFLOW);self.assertEqual(p['status'],'INTENT_WORKFLOW_PLANNED',p)
  self.assertFalse(p['attempted']);v=run_workflow(self.e,p['steps'],'execute');self.assertEqual(v['status'],'WORKFLOW_EXECUTED')
  self.assertEqual(next(x['receipt']['result']['quantile'] for x in v['steps'] if x['id']=='follow'),3)
if __name__=='__main__':unittest.main()
