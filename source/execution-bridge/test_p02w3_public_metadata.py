import unittest,json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
P=Path(__file__).resolve().parent.parent
NEW=json.loads((P/'p02w3-candidates.json').read_text())
class PublicMetadataP02Wave3(unittest.TestCase):
 def test_registered_valid_plans_and_fixed_origins(self):
  ex=Executor()
  for route,p in NEW.items():
   with self.subTest(route=route):
    self.assertEqual(ex.run(route,p['sample'],'plan')['status'],'READY_TO_TEST')
    a=rest.validate(route,p['sample'])
    url=rest.url_for(route,a)
    self.assertEqual('https://'+urlsplit(url).netloc,p['origin'])
    self.assertEqual(urlsplit(url).scheme,'https')
    self.assertFalse(urlsplit(url).fragment or urlsplit(url).username)
    self.assertEqual(set(parse_qs(urlsplit(url).query)),set(p['query']))
    err=ex.run(route,{**p['sample'],'evil_url':'https://evil.example'},'execute')
    self.assertEqual(err['status'],'REFUSED');self.assertFalse(err['attempted'])
 def test_fixture_malformed_projection_and_origin_invariants(self):
  for route,p in NEW.items():
   with self.subTest(route=route):
    a=rest.validate(route,p['sample']);obj={}
    for field in p['pick']:
     v=obj;parts=field.split('.')
     for key in parts[:-1]: v=v.setdefault(key,{})
     v[parts[-1]]='fixture'
    obj['secret_unselected']='never_return'
    leaf=[obj] if p['kind']=='list' else obj
    for part in reversed(p['pointer'].split('/')[1:]):leaf=[leaf] if part=="0" else {part:leaf}
    r=rest.execute(route,a,lambda u,ct:leaf)
    result=r['records']
    self.assertEqual(r['returned_count'],1)
    self.assertNotIn('secret_unselected',result[0] if isinstance(result,list) else result)
    with self.assertRaises(ProviderError):rest.execute(route,a,lambda u,ct:{'unexpected':'shape'})
 def test_cross_origin_and_range_refusals(self):
  ex=Executor()
  for route,args in [
   ('ons.dataset',{'dataset':'../private'}),
   ('ons.dataset',{'dataset':'https://evil.example'}),
   ('ons.datasets',{'limit':11}),
   ('ons.datasets',{'limit':True}),
   ('ons.version',{'dataset':'cpih01','edition':'time-series','version':'-1'}),
   ('ons.version',{'dataset':'cpih01','edition':'../','version':'6'}),
   ('bls.series',{'series':'../../secret'}),
   ('maven.search',{'query':'guice&rows=9999','limit':3}),
   ('maven.versions',{'coordinate':'g:com.google.inject OR a:guice','limit':3}),
   ('goproxy.latest',{'module':'golang.org/x/../text'}),
   ('goproxy.version',{'module':'golang.org/x/text','version':'../etc'})]:
   if route not in NEW:continue
   with self.subTest(route=route,args=args):
    r=ex.run(route,args,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_public_fixed_query(self):
  if 'maven.search' not in NEW:self.skipTest('Route not admitted')
  a={'query':'guice','limit':3}
  u=rest.url_for('maven.search',rest.validate('maven.search',a))
  self.assertEqual(urlsplit(u).netloc,'search.maven.org')
  self.assertEqual(parse_qs(urlsplit(u).query),{'q':[a['query']],'rows':['3'],'wt':['json']})
if __name__=='__main__':unittest.main()
