import unittest
from pocket_executor import Executor
from workflow import run_workflow
def ref(i,p):return {'$ref':i,'path':p}
def step(i,r,a):return {'id':i,'route':r,'arguments':a}
N=step('normalize','math.normalize',{'values':[1,3,5]})
L=step('lag','math.lag',{'values':[2,4,6],'period':1})
T=step('lines','text.lines',{'text':'first\nsecond','start':1,'limit':2})
S=step('summary','math.summary',{'values':[1,3]})
H=step('hist','math.histogram',{'values':[1,2,3,4],'edges':[0,2,5]})
BAD=[
 [T,step('bad','math.summary',{'values':[ref('lines','/lines/0')]})],
 [T,step('bad','math.sha256',{'text':ref('lines','/lines/01')})],
 [S,step('bad','data.json_pointer',{'value':ref('summary','/mean/foo'),'pointer':''})],
 [N,step('bad','math.sha256',{'text':ref('normalize','/values/0')})],
 [H,step('bad','text.metrics',{'text':ref('hist','/counts/0')})],
 [L,step('bad','math.summary',{'values':ref('lag','/values')})],
 [L,step('bad','math.summary',{'values':[ref('lag','/values/0')]})],
]
GOOD=[N,L,T,H,step('norm_mean','math.summary',{'values':ref('normalize','/values')}),step('lag_value','math.quantile',{'values':[ref('lag','/values/1'),ref('hist','/counts/0')],'q':.5}),step('first_text','math.sha256',{'text':ref('lines','/lines/0')}),{**step('null_guard','text.metrics',{'text':'guard'}),'when':{**ref('lag','/values/0'),'equals':None}}]
class P15g(unittest.TestCase):
 def setUp(self):self.calls=[];self.e=Executor(lambda *x:self.calls.append(x))
 def test_provably_invalid_before_dispatch(self):
  external=step('network','github.repository',{'repo':'octocat/Hello-World'})
  for s in BAD:
   for mode in ('plan','execute'):
    with self.subTest(s=s,mode=mode):
     r=run_workflow(self.e,[external,*s],mode);self.assertEqual(r['status'],'REFUSED',r);self.assertFalse(r['attempted']);self.assertEqual(self.calls,[])
 def test_real_typed_arrays(self):
  p=run_workflow(self.e,GOOD,'plan');self.assertEqual(p['status'],'WORKFLOW_PLANNED')
  r=run_workflow(self.e,GOOD,'execute');self.assertEqual(r['status'],'WORKFLOW_EXECUTED',r);by={x['id']:x['receipt'] for x in r['steps']};self.assertEqual(by['norm_mean']['result']['mean'],0.5);self.assertEqual(by['lag_value']['result']['quantile'],1.5);self.assertEqual(by['null_guard']['result']['words'],1);self.assertEqual(self.calls,[])
 def test_unknown_path_not_invented(self):
  x=[S,step('deferred','math.sha256',{'text':ref('summary','/unlisted')})];p=run_workflow(self.e,x,'plan');self.assertEqual(p['status'],'WORKFLOW_PLANNED');r=run_workflow(self.e,x,'execute');self.assertEqual(r['status'],'WORKFLOW_PARTIAL');self.assertEqual(r['steps'][-1]['receipt']['status'],'REFERENCE_FAILED')
 def test_pause_cancel(self):
  p=run_workflow(self.e,GOOD,'execute',{'max_new_steps':4});self.assertEqual(p['status'],'WORKFLOW_PAUSED');r=run_workflow(self.e,GOOD,'execute',{'checkpoint':p['checkpoint']});self.assertEqual(r['status'],'WORKFLOW_EXECUTED');self.assertEqual(r['replayed_steps'],4)
  c=run_workflow(self.e,GOOD,'execute',{'cancel':True});self.assertEqual(c['status'],'WORKFLOW_CANCELLED');self.assertFalse(c['attempted'])
if __name__=='__main__':unittest.main()
