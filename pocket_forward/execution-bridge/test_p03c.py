import copy,json,unittest
from pathlib import Path
from pocket_executor import Executor,ProviderError,Refused
from upstream_public import PINS,execute,validate
root=Path(__file__).resolve().parent.parent
CASES=json.loads((root/'p03c-cases.json').read_text())
PROBES={k:json.loads((root/'p03c-evidence'/(PINS[k]['name']+'-probe.json')).read_text()) for k in CASES}
class Fake:
 def __init__(self,route,kind):self.route=route;self.kind=kind;self.calls=0
 def initialize(self):pass
 def list_tools(self):
  p=PINS[self.route];t={'name':p['name'],'inputSchema':copy.deepcopy(p['schema']),'outputSchema':copy.deepcopy(p['outputSchema']),'annotations':{'readOnlyHint':True}}
  if self.kind=='drift':t['outputSchema']={}
  if self.kind=='write':t['annotations']['readOnlyHint']=False
  return [t]
 def call_tool(self,name,args):
  self.calls+=1;d=copy.deepcopy(PROBES[self.route]);x=d['structuredContent']
  if self.kind=='invalid':
   if self.route.endswith('geocode'):x['lat']=91
   elif self.route.endswith('places'):x['results'][0]['lng']=True
   else:x['duration_min']=-1
  return d
class P03C(unittest.TestCase):
 def test_valid_actual_fixtures(self):
  for route,a in CASES.items():
   f=Fake(route,'ok');r=execute(route,validate(route,a),lambda p:f)
   v=json.loads(r['content'][0]['text']);self.assertEqual(f.calls,1)
   self.assertNotIn('embed_url',v);self.assertNotIn('address',v)
   if 'results' in v:self.assertTrue(v['results']);self.assertNotIn('address',v['results'][0])
   if route.endswith('geocode'):self.assertEqual(v,PROBES[route]['structuredContent'])
   if route.endswith('route_estimate'):self.assertEqual(v['distance_km'],80.3)
 def test_reject_bad_inputs(self):
  e=Executor(lambda *x:self.fail('unexpected network'))
  for route,a in [('siemens.public_geocode',{'address':'123 Private Address','region':'DE'}),('siemens.public_places',{'query':'Munich\n','region':'DE'}),('siemens.public_route_estimate',{'origin':'Munich','destination':'Augsburg','mode':'flying'}),('siemens.public_geocode',{'address':'Munich','region':'DE','password':'x'}),('siemens.public_route_estimate',{'origin':'Munich','destination':'Augsburg','mode':'walking','waypoints':[]})]:
   self.assertEqual(e.run(route,a,'execute')['status'],'REFUSED')
 def test_drift_invalid(self):
  for route,a in CASES.items():
   for kind in ('drift','write','invalid'):
    f=Fake(route,kind)
    with self.assertRaises(ProviderError):execute(route,validate(route,a),lambda p:f)
    self.assertEqual(f.calls,1 if kind=='invalid' else 0)
