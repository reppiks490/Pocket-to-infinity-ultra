import json,unittest
from pathlib import Path
from upstream_public import PINS,execute,validate
from pocket_executor import Executor,ProviderError,Refused
cases=json.loads((Path(__file__).parent.parent/'p03-cases.json').read_text())
class Fixture:
 def __init__(self,route,mode='ok'):self.pin=PINS[route];self.mode=mode;self.calls=[]
 def initialize(self):pass
 def list_tools(self):
  p=self.pin;hint=None if p.get('reviewedMissingHint') else True
  return [{'name':p['name'],'inputSchema':{'type':'object'} if self.mode=='drift' else p['schema'],'annotations':{'readOnlyHint':False if self.mode=='write' else hint}}]
 def call_tool(self,n,a):self.calls.append((n,a));return {'content':[{'type':'text','text':json.dumps({'status':'error' if self.mode=='business-error' else 'success','fixture':True})}]}
class TestP03(unittest.TestCase):
 def test_routes(self):
  for k,a in cases.items():
   with self.subTest(route=k):
    c=Fixture(k);p=Executor().run(k,a,'plan');self.assertEqual(p['status'],'READY_TO_TEST',p)
    r=execute(k,validate(k,a),lambda _:c);self.assertEqual(r['upstream_tool'],PINS[k]['name']);self.assertEqual(len(c.calls),1)
 def test_refused(self):
  bad=[('earthdata.collections',{}),('earthdata.collections',{'keyword':'foo','limit':50}),('earthdata.granules',{'collection_concept_id':'https://evil.example'}),('earthdata.granules',{'collection_concept_id':'C1-TEST','temporal_start_date':'2024-02-31T00:00:00Z'}),('earthdata.granules',{'collection_concept_id':'C1-TEST','temporal_start_date':'2024-03-01T00:00:00Z','temporal_end_date':'2024-01-01T00:00:00Z'}),('siemens.developer_search',{'query':'x','portalUrl':'https://evil.example'}),('siemens.search',{'scope':'contacts','query':'x'}),('siemens.search',{'scope':'pages','query':'x','summaryLevel':'detailed'})]
  for k,a in bad:
   with self.subTest(route=k,args=a):
    r=Executor().run(k,a,'execute');self.assertEqual(r['status'],'REFUSED',r);self.assertFalse(r['attempted'])
 def test_provider_refused(self):
  k='earthdata.collections'
  for m in ['drift','write','business-error']:
   c=Fixture(k,m)
   with self.assertRaises(ProviderError):execute(k,validate(k,cases[k]),lambda _:c)
   self.assertEqual(len(c.calls),1 if m=='business-error' else 0)
