"""Reviewed public route contracts are distinct from upstream schema pins."""
import json,re,unittest
from pathlib import Path
from pocket_executor import Executor,digest
from upstream_public import PINS,execute,validate,ProviderError
ROOT=Path(__file__).resolve().parent.parent
CASES=json.loads((ROOT/'galaxy/examples.json').read_text())
ROUTES=[r for r,p in PINS.items() if r.startswith(('nuxt.','nuxt_ui.')) and 'publicInputSchema' in p]
BAD={'nuxt.deploy_providers':{'context':'example'},'nuxt.documentation_pages':{'search':'routing','limit':200},'nuxt.module_metadata':{'slug':'@nuxt/ui'},'nuxt_ui.find_components':{'category':'layout'},'nuxt_ui.component_api':{'componentName':'Button','full':True},'nuxt_ui.find_composables':{},'nuxt_ui.list_templates':{'framework':'other'},'nuxt_ui.template_metadata':{'templateName':'../other'},'nuxt_ui.find_icon_names':{'query':'home','collection':'mdi','limit':999}}
class P03N(unittest.TestCase):
 def test_contracts_are_closed_and_plan_examples(self):
  e=Executor(lambda *x:self.fail('network'))
  self.assertEqual(set(ROUTES),set(BAD))
  for route in ROUTES:
   with self.subTest(route=route):
    p=PINS[route];d=e.describe(route);self.assertEqual(d['input_schema'],p['publicInputSchema']);self.assertEqual(d['schema_sha256'],digest(p['publicInputSchema']));self.assertNotEqual(digest(p['schema']),d['schema_sha256']);self.assertIs(d['input_schema']['additionalProperties'],False);self.assertEqual(e.run(route,CASES[route],'plan')['status'],'READY_TO_TEST');self.assertEqual(e.run(route,BAD[route],'plan')['status'],'REFUSED')
 def test_terminal_newline_boundary(self):
  e=Executor(lambda *x:self.fail("network"))
  for route in ROUTES:
   for key,prop in PINS[route]["publicInputSchema"]["properties"].items():
    if "pattern" not in prop:continue
    a=dict(CASES[route]);a[key]+="\n"
    self.assertIsNone(re.search(prop["pattern"],a[key]),route)
    self.assertEqual(e.run(route,a,"plan")["status"],"REFUSED")
 def test_distinct_raw_pin_still_required(self):
  route='nuxt_ui.find_icon_names';pin=PINS[route];calls=[]
  class Fake:
   def initialize(self):pass
   def list_tools(self):return [{'name':pin['name'],'inputSchema':pin['publicInputSchema'],'annotations':{'readOnlyHint':True,'openWorldHint':False}}]
   def call_tool(self,*x):calls.append(x);raise AssertionError('Must retain raw upstream pin')
  with self.assertRaises(ProviderError):execute(route,validate(route,CASES[route]),lambda _:Fake())
  self.assertEqual(calls,[])
