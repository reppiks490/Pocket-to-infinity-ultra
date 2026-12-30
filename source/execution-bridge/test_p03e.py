import copy,json,unittest
from pathlib import Path
from pocket_executor import Executor,ProviderError,Refused
from upstream_public import PINS,execute,validate
root=Path(__file__).resolve().parent.parent
CASES=json.loads((root/'p03e-cases.json').read_text())
PROBES={k:json.loads((root/'p03e-evidence'/(PINS[k]['name']+'.json')).read_text()) for k in CASES}
class Fake:
 def __init__(self,route,mode):self.route=route;self.mode=mode;self.calls=0
 def initialize(self):pass
 def list_tools(self):
  p=PINS[self.route];return [{'name':p['name'],'inputSchema':{} if self.mode=='input' else p['schema'],'outputSchema':{} if self.mode=='output' else p['outputSchema'],'annotations':{'readOnlyHint':self.mode!='write'}}]
 def call_tool(self,name,args):
  self.calls+=1;r=copy.deepcopy(PROBES[self.route]);d=r['structuredContent']
  if self.mode=='error':d['error']={'code':1}
  if self.mode=='bad':
   if self.route.endswith('metrics'):d['records'][0]['pmid']='1'
   elif self.route.endswith('lookup'):d['results'][0]['key']='wrong'
   else:d['sourcePmid']='1'
  return r
class P03E(unittest.TestCase):
 def test_actual_fixtures_and_drift(self):
  for route,a in CASES.items():
   for mode in ('ok','input','output','write','error','bad'):
    f=Fake(route,mode)
    if mode=='ok':
     r=execute(route,validate(route,a),lambda _:f);v=json.loads(r['content'][0]['text']);self.assertIn('scope',v);self.assertEqual(f.calls,1)
    else:
     with self.assertRaises(ProviderError):execute(route,validate(route,a),lambda _:f)
     self.assertEqual(f.calls,int(mode in ('error','bad')))
 def test_input_refusals(self):
  e=Executor(lambda *x:self.fail('network'))
  for route,a in CASES.items():
   self.assertEqual(e.run(route,a,'plan')['status'],'READY_TO_TEST')
   self.assertEqual(e.run(route,{**a,'token':'x'},'execute')['status'],'REFUSED')
  for route,a in [('pubmed.citation_metrics',{'pmids':['1','1']}),('pubmed.citation_metrics',{'pmids':['1'],'includeClinicalCitations':True}),('pubmed.citation_lookup',{'citations':[{'journal':'A|B','year':'2010','volume':'1','firstPage':'1'}]}),('pubmed.related_articles',{'pmid':'1','query':'private@example.com'}),('pubmed.related_articles',{'pmid':'1','maxResults':50})]:
   self.assertEqual(e.run(route,a,'execute')['status'],'REFUSED')
