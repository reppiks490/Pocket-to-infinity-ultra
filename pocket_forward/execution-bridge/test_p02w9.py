import json,unittest
from pathlib import Path
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
SPECS=json.loads((Path(__file__).parent.parent/'p02w9-candidates.json').read_text())
class P02w9(unittest.TestCase):
 def test_declared_routes(self):
  e=Executor()
  for route,p in SPECS.items():
   with self.subTest(route=route):
    a=p['sample'];v=rest.validate(route,a)
    self.assertEqual(e.run(route,a,'plan')['status'],'READY_TO_TEST')
    if 'limit' in p['fields']:
     for bad in (True,0,11):
      with self.assertRaises(Refused):rest.validate(route,{**a,'limit':bad})
    with self.assertRaises(Refused):rest.validate(route,{**a,'url':'https://example.invalid'})
    self.assertTrue(rest.url_for(route,v).startswith(p['origin']+'/'))
    obj={};expect={}
    for k in p['pick']:
     leaf=obj;parts=k.split('.')
     for x in parts[:-1]:leaf=leaf.setdefault(x,{})
     leaf[parts[-1]]=expect[k]=None if k in ('public_updated_at','expirationDate') else k+'-fixture'
    if route=='govuk.content_metadata':obj['base_path']=expect['base_path']='/'+a['slug']
    if route=='nws.zone_metadata':obj.update(id=a['zone'],name='Fixture zone',type='forecast');expect.update(id=a['zone'],name='Fixture zone',type='forecast')
    if route=='nws.zone_forecast':obj.update(number=1,name='Today',detailedForecast='Fixture forecast');expect.update(number=1,name='Today',detailedForecast='Fixture forecast')
    obj['ignored']='must not leak'
    val=[obj] if p['kind']=='list' else obj
    for x in reversed(p['pointer'].split('/')[1:]):val={x:val}
    z=rest.execute(route,v,lambda *_:val)
    self.assertEqual(z['returned_count'],1);self.assertEqual(z['records'],[expect] if p['kind']=='list' else expect)
    with self.assertRaises(ProviderError):rest.execute(route,v,lambda *_:{"wrong":[]})
 def test_identifier_controls(self):
  for route,k,bad in [('govuk.guidance_search','query',''),('govuk.content_metadata','slug','../vat-rates'),('nws.zone_metadata','zone','KSZXYZ'),('nws.zone_forecast','zone','../KSZ039')]:
   if route in SPECS:
    with self.subTest(route=route),self.assertRaises(Refused):rest.validate(route,{**SPECS[route]['sample'],k:bad})
if __name__=='__main__':unittest.main()
