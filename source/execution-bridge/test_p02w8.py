import unittest,json
from pathlib import Path
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
SPECS=json.loads((Path(__file__).parent.parent/'p02w8-candidates.json').read_text())
class P02w8(unittest.TestCase):
 def test_declared_routes(self):
  e=Executor()
  for route,p in SPECS.items():
   with self.subTest(route=route):
    a=p['sample'];v=rest.validate(route,a)
    self.assertEqual(e.run(route,a,'plan')['status'],'READY_TO_TEST')
    for bad in (True,0,11):
     with self.assertRaises(Refused):rest.validate(route,{**a,'limit':bad})
    with self.assertRaises(Refused):rest.validate(route,{**a,'url':'https://example.invalid'})
    url=rest.url_for(route,v);self.assertTrue(url.startswith(p['origin']+'/'))
    fixture={k:None if k in ('closed','close_today_bal') else str(k)+'-fixture' for k in p['pick']}
    fixture['ignored']='must not leak'
    r=rest.execute(route,v,lambda *_:{p['pointer'][1:]:[fixture]})
    self.assertEqual(r['returned_count'],1);self.assertEqual(r['records'],[{k:fixture[k] for k in p['pick']}])
    with self.assertRaises(ProviderError):rest.execute(route,v,lambda *_:{"wrong":[]})
 def test_event_query(self):
  route='eonet.events'
  if route not in SPECS:self.skipTest('not qualified')
  a=SPECS[route]['sample']
  for x in ({'category':'../bad'},{'status':'recent'},{'days':91},{'days':True}):
   with self.assertRaises(Refused):rest.validate(route,{**a,**x})
  self.assertEqual(rest.validate(route,{'category':'wildfires'}),{'category':'wildfires','status':'all','days':30,'limit':3})
if __name__=='__main__':unittest.main()
