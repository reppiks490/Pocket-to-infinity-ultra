import unittest,json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
P=Path(__file__).resolve().parent.parent
NEW=json.loads((P/'p02-candidates.json').read_text())
class PublicMetadataP02(unittest.TestCase):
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
    if route=='clinicaltrials.study':obj['protocolSection']['identificationModule']['nctId']=a['nct_id']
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
   ('clinicaltrials.study',{'nct_id':'../NCT04368728'}),
   ('nws.point',{'latitude':'90.1','longitude':'0'}),
   ('nws.point',{'latitude':'0','longitude':'181'}),
   ('nws.point',{'latitude':'0/../','longitude':'0'}),
   ('nws.station',{'station':'../foo'}),
   ('nws.forecast',{'office':'TOP','x':-1,'y':80,'limit':1}),
   ('nws.forecast',{'office':'TOP','x':1,'y':80,'limit':21}),
   ('ncbi.entrez_search',{'database':'secret','query':'x','limit':1,'offset':0}),
   ('ncbi.entrez_search',{'database':'pubmed','query':'x','limit':1,'offset':9901}),
   ('ncbi.related_records',{'source_db':'pubmed','target_db':'pmc','identifier':'../etc'}),
   ('openfda.food_enforcement',{'query':'foo','limit':6})]:
   with self.subTest(route=route,args=args):
    r=ex.run(route,args,'execute');self.assertEqual(r['status'],'REFUSED');self.assertFalse(r['attempted'])
 def test_search_term_cannot_change_host_or_add_query_parameter(self):
  a={'query':'x&api_key=evil#https://example.net','limit':2}
  u=rest.url_for('clinicaltrials.search',rest.validate('clinicaltrials.search',a))
  self.assertEqual(urlsplit(u).netloc,'clinicaltrials.gov')
  self.assertEqual(parse_qs(urlsplit(u).query)['query.cond'],[a['query']])
  self.assertNotIn('api_key',parse_qs(urlsplit(u).query))
if __name__=='__main__':unittest.main()
