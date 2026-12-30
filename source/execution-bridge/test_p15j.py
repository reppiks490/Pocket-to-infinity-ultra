import unittest,json
from pocket_executor import Executor
from workflow import run_workflow
def step(id,route,args,when=None):
 return dict(id=id,route=route,arguments=args,**({'when':when} if when else {}))
def ref(id,path):return {'$ref':id,'path':path}
def output(name,step,path):return dict(name=name,step=step,path=path)
def fixtures():
 steps=[step('text','text.metrics',{'text':'two words'}),step('hash','math.sha256',{'text':'example'}),step('sum','math.summary',{'values':[ref('text','/words'),4]}),step('skip','math.sha256',{'text':'no'},dict(ref('text','/words'),equals=99)),step('opaque','data.json_pointer',{'value':{'known':'yes'},'pointer':''})]
 outputs=[output('words','text','/words'),output('hash','hash','/sha256'),output('mean','sum','/mean'),output('skipped','skip','/sha256'),output('unknown','opaque','/value/missing')]
 return steps,outputs
def project(r):return {'status':r['status'],'outputs':r.get('outputs'),'step_states':[{ 'id':x['id'],'status':x['receipt']['status']} for x in r.get('steps',[])]}
class P15J(unittest.TestCase):
 def setUp(self):self.calls=[];self.e=Executor(lambda *x:self.calls.append(x))
 def test_named_outputs(self):
  s,o=fixtures();plan=run_workflow(self.e,s,'plan',{'outputs':o});self.assertEqual(plan['output_plan'],o);self.assertEqual(plan['status'],'WORKFLOW_PLANNED');self.assertFalse(plan['attempted'])
  r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual(r['status'],'WORKFLOW_EXECUTED');self.assertEqual([x['status'] for x in r['outputs']],['AVAILABLE','AVAILABLE','AVAILABLE','STEP_UNAVAILABLE','REFERENCE_FAILED']);self.assertEqual(r['outputs'][0]['value'],2);self.assertEqual(r['outputs'][2]['value'],3);self.assertEqual(r['outputs'][3]['step_status'],'BRANCH_SKIPPED')
  self.assertEqual(self.calls,[])
  p=run_workflow(self.e,s,'execute',{'max_new_steps':2,'outputs':o});self.assertEqual(p['status'],'WORKFLOW_PAUSED');self.assertEqual([x['status'] for x in p['outputs']],['AVAILABLE','AVAILABLE','PENDING','PENDING','PENDING'])
  q=run_workflow(self.e,s,'execute',{'checkpoint':p['checkpoint'],'outputs':o});self.assertEqual(project(q),project(r))
 def test_refusals(self):
  s,o=fixtures()
  for bad in [[],o*4,[output('dupe','text','/words')]*2,[output('x','missing','')],[output('x','text','/words/a')],[output('x','hash','/bad~2')],[output('bad name','text','/words')]]:
   for mode in ['plan','execute']:
    r=run_workflow(self.e,s,mode,{'outputs':bad});self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
  self.assertEqual(run_workflow(self.e,s,'execute',{'cancel':True,'outputs':o})['status'],'REFUSED')
  self.assertEqual(self.calls,[])
 def test_output_limit(self):
  s=[step('p','data.json_pointer',{'value':'x'*8190,'pointer':''})]
  o=[output('one','p','/value'),output('two','p','/value'),output('three','p','/value')]
  r=run_workflow(self.e,s,'execute',{'outputs':o});self.assertEqual(r['status'],'WORKFLOW_EXECUTED');self.assertEqual([x['status'] for x in r['outputs']],['AVAILABLE','AVAILABLE','OUTPUT_LIMIT']);self.assertEqual(r['output_value_bytes'],16384);self.assertNotIn('value',r['outputs'][2]);self.assertEqual(len(r['steps'][0]['receipt']['result']['value']),8190)
 def test_partial(self):
  s=[step('a','math.summary',{'values':[1,2]}),step('b','math.sha256',{'text':ref('a','/missing')})]
  r=run_workflow(self.e,s,'execute',{'outputs':[output('bhash','b','/sha256')]});self.assertEqual(r['status'],'WORKFLOW_PARTIAL');self.assertEqual(r['outputs'][0]['step_status'],'REFERENCE_FAILED')
if __name__=='__main__':unittest.main()
