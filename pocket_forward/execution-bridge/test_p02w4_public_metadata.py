import unittest,json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
P=Path(__file__).resolve().parent.parent
NEW=json.loads((P/'p02w4-candidates.json').read_text())
class PublicMetadataP02Wave4(unittest.TestCase):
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
   ('ukparliament.bill',{'bill_id':'../private'}),
   ('ukparliament.bill',{'bill_id':'https://evil.example'}),
   ('ukparliament.bills',{'query':'energy','limit':11}),
   ('ukparliament.bills',{'query':'energy&Take=999','limit':3}),
   ('ukparliament.bills',{'query':'energy','limit':True}),
   ('ukparliament.bill_stages',{'bill_id':'-1','limit':3}),
   ('usgswater.monitoring_location',{'site':'USGS-../abc'}),
   ('usgswater.daily_value',{'site':'USGS-01376520','date':'2023-09-25/2026-01-01','parameter':'00095','limit':3}),
   ('usgswater.daily_value',{'site':'USGS-01376520','date':'2023-09-25','parameter':'*','limit':3}),
   ('eurostat.population',{'geo':'DE,FR','year':'2024'}),
   ('eurostat.population',{'geo':'DE','year':'2024&unit=ALL'})]:
   if route not in NEW:continue
   with self.subTest(route=route,args=args):
    r=ex.run(route,args,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_public_fixed_query(self):
  if 'eurostat.population' not in NEW:self.skipTest('Route not admitted')
  a={'geo':'DE','year':'2024'}
  u=rest.url_for('eurostat.population',rest.validate('eurostat.population',a))
  self.assertEqual(urlsplit(u).netloc,'ec.europa.eu')
  self.assertEqual(parse_qs(urlsplit(u).query),{'geo':['DE'],'time':['2024'],'lang':['en'],'age':['TOTAL'],'sex':['T'],'unit':['NR']})
if __name__=='__main__':unittest.main()
