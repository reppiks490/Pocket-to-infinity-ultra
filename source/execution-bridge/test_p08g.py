import copy,json,unittest
from pathlib import Path
from universe_rest import validate,execute,PINS
from pocket_executor import Executor,ProviderError,Refused
ROUTES=('crossref.funder','crossref.journal','crossref.prefix','crossref.funder_works')
FIXTURES={
'crossref.funder':{'id':'100000001','name':'National Science Foundation','uri':'https://doi.org/10.13039/100000001'},
'crossref.journal':{'title':'Nature','publisher':'Publisher','ISSN':['0028-0836'],'coverage':{'example':0.5}},
'crossref.prefix':{'prefix':'https://id.crossref.org/prefix/10.1038','name':'Publisher','member':'https://id.crossref.org/member/297'},
'crossref.funder_works':[{'DOI':'10.1000/example','title':['Metadata title'],'funder':[{'DOI':'10.13039/100000001','name':'NSF','award':['Example']}]}]}
def raw(route,v):return {'message':{'items':v} if route=='crossref.funder_works' else v}
class P08g(unittest.TestCase):
 def test_exact_source_and_projection(self):
  for r in ROUTES:
   with self.subTest(route=r):
    a=PINS[r]['sample'];self.assertEqual(Executor().run(r,a,'plan')['status'],'READY_TO_TEST')
    x=execute(r,validate(r,a),lambda u,h:raw(r,FIXTURES[r]));self.assertEqual(x['records'],FIXTURES[r]);self.assertEqual(x['source_provider'],'api.crossref.org')
 def test_identity_spoof(self):
  for r in ROUTES:
   x=copy.deepcopy(FIXTURES[r])
   if r=='crossref.funder':x['id']='100000002'
   elif r=='crossref.journal':x['ISSN']=['1234-5678']
   elif r=='crossref.prefix':x['prefix']='https://id.crossref.org/prefix/10.1000'
   else:x[0]['funder'][0]['DOI']='10.13039/100000002'
   with self.subTest(route=r),self.assertRaises(ProviderError):execute(r,validate(r,PINS[r]['sample']),lambda u,h:raw(r,x))
 def test_invalid_inputs(self):
  for r,a in [('crossref.funder',{'id':'../1'}),('crossref.journal',{'issn':'1234-5678'}),('crossref.prefix',{'prefix':'http://evil.test'}),('crossref.funder_works',{'id':'100000001','limit':11})]:
   with self.subTest(route=r),self.assertRaises(Refused):validate(r,a)
if __name__=='__main__':unittest.main()
