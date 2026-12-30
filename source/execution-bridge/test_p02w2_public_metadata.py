import unittest,json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
P=Path(__file__).resolve().parent.parent
NEW=json.loads((P/'p02w2-candidates.json').read_text())
class PublicMetadataP02Wave2(unittest.TestCase):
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
    if route=='datacite.doi':obj['doi']=a['doi']
    obj['secret_unselected']='never_return'
    leaf=[obj] if p['kind']=='list' else obj
    for part in reversed(p['pointer'].split('/')[1:]):leaf={part:leaf}
    r=rest.execute(route,a,lambda u,ct:leaf)
    result=r['records']
    self.assertEqual(r['returned_count'],1)
    self.assertNotIn('secret_unselected',result[0] if isinstance(result,list) else result)
    with self.assertRaises(ProviderError):rest.execute(route,a,lambda u,ct:{'unexpected':'shape'})
 def test_cross_origin_and_range_refusals(self):
  ex=Executor()
  for route,args in [
   ('noaa_coops.station',{'station':'../9414290'}),
   ('noaa_coops.datums',{'station':'9414290?x=1'}),
   ('noaa_coops.sensors',{'station':9414290}),
   ('federalregister.document',{'document':'../../document'}),
   ('federalregister.search',{'query':'water','limit':11}),
   ('federalregister.search',{'query':'water','limit':True}),
   ('federalregister.agency',{'agency':'//evil.example'}),
   ('datacite.doi',{'doi':'10.14454/../abc'})]:
   if route not in NEW:continue
   with self.subTest(route=route,args=args):
    r=ex.run(route,args,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_search_term_cannot_change_host_or_add_query_parameter(self):
  if 'federalregister.search' not in NEW:self.skipTest('Route not admitted')
  a={'query':'x&api_key=evil#https://example.net','limit':2}
  u=rest.url_for('federalregister.search',rest.validate('federalregister.search',a))
  self.assertEqual(urlsplit(u).netloc,'www.federalregister.gov')
  self.assertEqual(parse_qs(urlsplit(u).query)['conditions[term]'],[a['query']])
  self.assertNotIn('api_key',parse_qs(urlsplit(u).query))
if __name__=='__main__':unittest.main()
