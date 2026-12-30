import unittest
from pocket_executor import Executor
from workflow import run_workflow
def step(i,r,a,**kw):return {'id':i,'route':r,'arguments':a,**kw}
def ref(i,p):return {'$ref':i,'path':p}
class P15c(unittest.TestCase):
 def setUp(self):
  self.calls=[];self.e=Executor(lambda *a:self.calls.append(a))
  self.first=step('base','math.summary',{'values':[1,2,3]})
  self.network=step('network','github.repository',{'repo':'octocat/Hello-World'})
 def refuse(self,s):
  for mode in ('plan','execute'):
   r=run_workflow(self.e,[self.network,self.first,s],mode);self.assertEqual(r['status'],'REFUSED',r);self.assertFalse(r['attempted']);self.assertEqual(self.calls,[])
 def test_guarded_invalid_literal(self):
  self.refuse(step('bad','math.sha256',{'text':33},when={'$ref':'base','path':'/mean','equals':3}))
 def test_wrong_derived_fields(self):
  self.refuse(step('bad','math.quantile',{'values':[ref('base','/mean')],'unknown':.5}))
 def test_known_type_mismatch(self):
  self.refuse(step('bad','math.sha256',{'text':ref('base','/mean')}))
 def test_invalid_literal_sibling(self):
  self.refuse(step('bad','math.quantile',{'values':[ref('base','/mean'),'oops'],'q':.5}))
 def test_valid_typed_workflow(self):
  steps=[self.first,step('metric','text.metrics',{'text':'one two three'}),step('q','math.quantile',{'values':[ref('base','/mean'),ref('metric','/words')],'q':.5}),step('digest','math.sha256',{'text':'done'},when={'$ref':'q','path':'/quantile','equals':2.5})]
  r=run_workflow(self.e,steps,'plan');self.assertEqual(r['status'],'WORKFLOW_PLANNED');self.assertEqual(r['reference_preflight']['typed_template_deferred'],['q'])
  got=run_workflow(self.e,steps,'execute');self.assertEqual(got['status'],'WORKFLOW_EXECUTED');self.assertEqual(got['steps'][2]['receipt']['result']['quantile'],2.5);self.assertEqual(self.calls,[])
 def test_unknown_reference_deferred(self):
  s=step('later','math.sha256',{'text':ref('base','/unlisted')})
  self.assertEqual(run_workflow(self.e,[self.first,s],'plan')['status'],'WORKFLOW_PLANNED')
  got=run_workflow(self.e,[self.first,s],'execute');self.assertEqual(got['status'],'WORKFLOW_PARTIAL');self.assertEqual(got['steps'][1]['receipt']['status'],'REFERENCE_FAILED')
 def test_nonscalar_branch_and_pair_length(self):
  self.refuse(step('bad','math.sha256',{'text':'done'},when={'$ref':'base','path':'','equals':3}))
  self.refuse(step('bad','math.correlation',{'x':[ref('base','/mean'),2],'y':[1,2,3]}))

 def test_guarded_invalid_numeric_dependency(self):
  self.refuse(step('bad','math.sha256',{'text':ref('base','/mean')},when={'$ref':'base','path':'/mean','equals':99}))
 def test_known_text_array_cannot_feed_numeric_array(self):
  lines=step('lines','text.lines',{'text':'1\n2','start':1,'limit':2})
  for mode in ('plan','execute'):
   got=run_workflow(self.e,[self.network,lines,step('bad','math.summary',{'values':ref('lines','/lines')})],mode)
   self.assertEqual(got['status'],'REFUSED');self.assertFalse(got['attempted']);self.assertEqual(self.calls,[])
 def test_real_numeric_array_lineage(self):
  steps=[step('returns','math.returns',{'values':[1,2,4],'kind':'simple'}),step('stats','math.summary',{'values':ref('returns','/returns')})]
  got=run_workflow(self.e,steps,'execute')
  self.assertEqual(got['status'],'WORKFLOW_EXECUTED');self.assertEqual(got['steps'][1]['receipt']['result']['mean'],1)
  self.assertEqual(self.calls,[])

 def test_known_array_branch_refused(self):
  lines=step('lines','text.lines',{'text':'1','start':1,'limit':1})
  got=run_workflow(self.e,[self.network,lines,step('bad','math.sha256',{'text':'do not run'},when={'$ref':'lines','path':'/lines','equals':'1'})],'execute')
  self.assertEqual(got['status'],'REFUSED'); self.assertFalse(got['attempted']);self.assertEqual(self.calls,[])
