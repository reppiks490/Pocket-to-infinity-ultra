"""Offline public documentation caller schema parity; no network."""
import json,pathlib,sys,unittest
from jsonschema import Draft7Validator
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'execution-bridge'))
from pocket_executor import Executor
from upstream_public import PINS
EX=json.loads((ROOT/'galaxy/examples.json').read_text())
ROUTES={k for k,v in PINS.items() if v['provider'] in ('deepwiki','aws','mrc','cloudflare_agents')}
POS=[(r,EX[r]) for r in sorted(ROUTES)]+[('deepwiki.ask',{'repoName':['pallets/flask','python/cpython'],'question':'How are modules organized?'}),('aws.search_docs',{'search_phrase':'Lambda docs','limit':4.0,'topics':['general','agent_skills']}),('aws.read_docs',{'requests':[{'url':'https://docs.aws.amazon.com/lambda/latest/dg/welcome.html','max_length':3000.0,'start_index':0.0}]}),('microsoft.roadmap_search',{'search':'Teams','skip':250.0,'include_facets':True}),('cloudflare.agent_docs',{'query':'agent state','k':2.0})]
BAD=[('deepwiki.structure',{'repoName':'flask'}),('deepwiki.contents',{'repoName':'pallets/flask\n'}),('deepwiki.ask',{'repoName':['a/b']*4,'question':'help'}),('deepwiki.ask',{'repoName':'a/b','question':' '}),('aws.list_regions',{'region':'us-east-1'}),('aws.retrieve_skill',{'skill_name':'public-skill','file':'readme'}),('aws.retrieve_skill',{'skill_name':'public-skill\n'}),('aws.search_docs',{'search_phrase':'docs','limit':None}),('aws.search_docs',{'search_phrase':'docs','limit':6}),('aws.search_docs',{'search_phrase':'docs','topics':None}),('aws.search_docs',{'search_phrase':'docs','topics':[]}),('aws.search_docs',{'search_phrase':'docs','topics':['unknown']}),('aws.read_docs',{'requests':[{'url':'https://docs.aws.amazon.com/lambda/','max_length':None}]}),('aws.read_docs',{'requests':[{'url':'https://learn.microsoft.com/'}]}),('aws.read_docs',{'requests':[{'url':'https://docs.aws.amazon.com/lambda/','start_index':1000001}]}),('aws.regional_availability',{'regions':['us-east-1'],'resource_type':'other','filters':['Lambda']}),('aws.regional_availability',{'regions':['us-east-1'],'resource_type':'product','filters':['Lambda'],'next_token':'page'}),('aws.regional_availability',{'regions':['us-'+('east-'*12)+'1'],'resource_type':'product','filters':['Lambda']}),('microsoft.roadmap_get',{'id':'123\n'}),('microsoft.azure_update_get',{'id':123}),('microsoft.roadmap_search',{'search':'Teams','filter':'topic'}),('microsoft.azure_updates',{'search':'Azure','include_facets':'true'}),('microsoft.azure_updates',{'search':'Azure','include_facets':None}),('microsoft.azure_updates',{'search':'Azure','skip':None}),('microsoft.azure_updates',{'search':'Azure','skip':251}),('cloudflare.agent_docs',{'query':'agent','k':None}),('cloudflare.agent_docs',{'query':'agent','k':2.5})]+[(r,{}) for r in sorted(ROUTES) if r!='aws.list_regions']
class Contract(unittest.TestCase):
 def test_schema_and_runtime(self):
  e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError('network forbidden')))
  for r,a in POS:
   with self.subTest(r=r,a=a):
    s=e.describe(r)['input_schema'];Draft7Validator.check_schema(s);self.assertTrue(Draft7Validator(s).is_valid(a));self.assertEqual(s,PINS[r]['publicInputSchema']);self.assertNotEqual(s,PINS[r]['schema']);v=e.run(r,a,'plan');self.assertEqual(v['status'],'READY_TO_TEST');self.assertFalse(v['attempted'])
  for r,a in BAD:
   with self.subTest(r=r,a=a):
    self.assertFalse(Draft7Validator(PINS[r]['publicInputSchema']).is_valid(a));v=e.run(r,a,'plan');self.assertEqual(v['status'],'REFUSED');self.assertFalse(v['attempted'])
if __name__=='__main__':unittest.main()
