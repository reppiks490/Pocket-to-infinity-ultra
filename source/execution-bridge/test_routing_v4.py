import unittest
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
MATRIX=[
 ('data schema',{'route_arguments':{'rows':[{'x':1}]},'resolve_by_schema':True},'MATCH_READY','data.schema_infer'),
 ('data schema',{'route_arguments':{'rows':[{'x':1}]},'resolve_by_schema':True,'limit':1},'MATCH_READY','data.schema_infer'),
 ('graph shortest distance',{'route_arguments':{'nodes':2,'edges':[[0,1,2]],'start':0,'end':1},'resolve_by_schema':True},'MATCH_READY','graph.shortest_path'),
 ('graph shortest distance',{'route_arguments':{'nodes':2,'edges':[[0,1,2]]},'resolve_by_schema':True},'MATCH_READY','graph.all_pairs_distance'),
 ('data schema',{'route_arguments':{'rows':[{'x':1}]}},'AMBIGUOUS',None),
 ('data schema',{'route_arguments':{},'resolve_by_schema':True},'AMBIGUOUS',None),
 ('data schema or rows',{'route_arguments':{'rows':[{'x':1}]},'resolve_by_schema':True},'AMBIGUOUS',None),
 ('graph shortest distance',{'route_arguments':{'nodes':2,'edges':[[0,1,2]],'start':0,'end':7},'resolve_by_schema':True},'AMBIGUOUS',None),
 ('interval overlapping coverage',{'route_arguments':{'rows':[{'g':'a','s':1,'e':2}],'group_keys':['g'],'start':'s','end':'e'},'resolve_by_schema':True},'AMBIGUOUS',None),
 ('interval overlapping coverage',{'route_arguments':{'rows':[{'g':'a','s':1,'e':2}],'group_keys':['g'],'start':'s','end':'e'},'resolve_by_schema':True,'limit':1},'AMBIGUOUS',None),
 ('data schema',{'route_arguments':{'rows':[{'x':1}]},'resolve_by_schema':'yes'},'REFUSED',None),
 ('mean median and shortest path',{'route_arguments':{'values':[1,2]},'resolve_by_schema':True},'AMBIGUOUS',None),
 ('math.summary',{'route_arguments':{'text':'x'},'resolve_by_schema':True},'NEEDS_INPUT',None),
 ('github metadata repository',{'route_arguments':{'repo':'a/b'},'resolve_by_schema':True,'allow_public':True},'AMBIGUOUS',None),
 ('please delete a repo and data schema',{'route_arguments':{'rows':[]},'resolve_by_schema':True},'OUT_OF_SCOPE',None),
 ('data schema',{'route_arguments':{'rows':{'$ref':'one','path':'/rows'}},'resolve_by_schema':True},'AMBIGUOUS',None),
 ('Find a backward as of lookup',{'route_arguments':{'left':[{'g':'a','t':2}],'right':[{'g':'a','t':1}],'group_keys':['g'],'left_time':'t','right_time':'t','tolerance':1}},'MATCH_READY','data.asof_lookup'),
 ('Calculate grouped ordered lag',{'route_arguments':{'rows':[{'g':'a','t':1,'v':2}],'group_keys':['g'],'order':'t','value':'v','offset':1}},'MATCH_READY','data.group_lag'),
 ('Compute interval coverage gaps',{'route_arguments':{'rows':[{'g':'a','s':1,'e':2}],'group_keys':['g'],'start':'s','end':'e'}},'MATCH_READY','data.interval_coverage')]
WORKFLOW={'resolve_by_schema':True,'workflow_intents':[{'id':'a','intent':'data schema','arguments':{'rows':[{'x':1},{'x':2}]}},{'id':'b','intent':'math.sha256','arguments':{'text':'verification'}}]}
class RoutingV4(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *a:self.fail('unexpected network'))
 def test_matrix(self):
  for q,o,s,r in MATRIX:
   with self.subTest(q=q,o=o):
    got=recommendation(self.e,q,o);self.assertEqual((got['status'],got.get('selected')),(s,r),got);self.assertFalse(got['attempted'])
    if r and o.get('resolve_by_schema'):self.assertEqual(got['candidates'][0]['route'],r);self.assertIn('schema disambiguation',got['candidates'][0]['reasons'])
 def test_actual_workflow(self):
  p=recommendation(self.e,'Local schema analysis',WORKFLOW);self.assertEqual(p['status'],'INTENT_WORKFLOW_PLANNED',p);self.assertFalse(p['attempted']);self.assertEqual(p['steps'][0]['route'],'data.schema_infer');out=run_workflow(self.e,p['steps'],'execute');self.assertEqual(out['status'],'WORKFLOW_EXECUTED');self.assertEqual(out['steps'][0]['receipt']['result']['row_count'],2)
 def test_unknown_contract_and_unbounded_near_set_abstain(self):
  from pocket_executor import Route
  a={'rows':[{'x':1}]};opts={'resolve_by_schema':True,'route_arguments':a,'limit':1}
  unknown=Route('data schema','fixture','local_compute',lambda a,h:{},lambda a:a)
  exe=Executor(lambda *x:self.fail('unexpected network'),approved_bindings={'data.schema_probe':unknown})
  self.assertEqual(recommendation(exe,'data schema',opts)['status'],'AMBIGUOUS')
  schema={'type':'object','properties':{'x':{'type':'integer'}},'required':['x'],'additionalProperties':False}
  def refuse(a):raise ValueError('fixture invalid')
  bindings={f'data.schema_probe{i}':Route('data schema','fixture','local_compute',lambda a,h:{},refuse,input_schema=schema) for i in range(8)}
  exe=Executor(lambda *x:self.fail('unexpected network'),approved_bindings=bindings)
  self.assertEqual(recommendation(exe,'data schema',opts)['status'],'AMBIGUOUS')
if __name__=='__main__':unittest.main()
