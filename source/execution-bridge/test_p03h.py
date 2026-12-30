import copy,json,unittest
from pathlib import Path
from pocket_executor import Executor,ProviderError
from upstream_public import PINS,execute,validate
root=Path(__file__).resolve().parent.parent
CASES=json.loads((root/'p03h-cases.json').read_text())
PROBES={k:json.loads((root/'p03h-evidence'/(PINS[k]['name']+'.json')).read_text()) for k in CASES}
class Fake:
 def __init__(self,route,mode):self.route=route;self.mode=mode;self.calls=0
 def initialize(self):pass
 def list_tools(self):
  p=PINS[self.route];ann={} if p.get("reviewedMissingHint") else {"readOnlyHint":True}
  if self.mode=="write":ann={"readOnlyHint":False}
  return [{"name":p["name"],"inputSchema":{} if self.mode=="drift" else p["schema"],"annotations":ann}]
 def call_tool(self,name,args):
  self.calls+=1;r=copy.deepcopy(PROBES[self.route])
  if self.mode=="error":r["isError"]=True
  if self.mode=="bad":
   r["content"][0]["text"]="{\"unexpected\":true}"
  return r
BAD=[("nuxt.deploy_providers",{"token":"x"}),("nuxt.documentation_pages",{"search":"middleware","limit":11}),("nuxt.documentation_pages",{"search":"https://other.test"}),("nuxt.module_metadata",{"slug":"../secret"}),("nuxt.module_metadata",{"slug":"image","includeReadme":True})]
class P03H(unittest.TestCase):
 def test_actual_fixtures_and_drift(self):
  for route,a in CASES.items():
   for mode in ('ok','drift','write','error','bad'):
    f=Fake(route,mode)
    if mode=='ok':
     r=execute(route,validate(route,a),lambda _:f);v=json.loads(r['content'][0]['text']);self.assertTrue('scope' in v or 'nuxt_compatibility' in v);self.assertEqual(f.calls,1)
    else:
     with self.assertRaises(ProviderError):execute(route,validate(route,a),lambda _:f)
     self.assertEqual(f.calls,int(mode in ('error','bad')))
 def test_input_refusals(self):
  e=Executor(lambda *x:self.fail('network'))
  for route,a in CASES.items():
   self.assertEqual(e.run(route,a,'plan')['status'],'READY_TO_TEST')
   self.assertEqual(e.run(route,{**a,'token':'x'},'execute')['status'],'REFUSED')
  for route,a in BAD:self.assertEqual(e.run(route,a,'execute')['status'],'REFUSED')
