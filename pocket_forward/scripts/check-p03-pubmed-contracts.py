"""Offline contract review, no direct provider requests."""
import json,pathlib,sys,unittest
from jsonschema import Draft7Validator
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'execution-bridge'))
from pocket_executor import Executor,Refused
from upstream_public import PINS,validate
EX=json.loads((ROOT/'galaxy/examples.json').read_text())
ROUTES={k for k,v in PINS.items() if v['provider']=='pubmed_public'}
POS=[(r,EX[r]) for r in sorted(ROUTES)]+[('pubmed.convert_ids',{'ids':['10.1234/ABC'],'idType':'doi'}),('pubmed.convert_ids',{'ids':['23456789'],'idType':'pmid'}),('pubmed.mesh_lookup',{'query':'A-','maxResults':5,'offset':100}),('pubmed.related_articles',{'pmid':'23456789'}),('pubmed.mesh_lookup',{'query':'public science','maxResults':3.0,'offset':0.0}),('europepmc.preprint_search',{'query':'public science','pageSize':3.0}),('pubmed.search_pmids',{'query':'public science','maxResults':1,'sort':'pub_date'}),('pubmed.citation_lookup',{'citations':[{'journal':'A','year':'2025','volume':'1','firstPage':'2'}]})]
BAD=[('pubmed.spell_check',{'query':'ab\n'}),('pubmed.spell_check',{'query':'a'}),('pubmed.mesh_lookup',{'query':'science','includeDetails':True}),('pubmed.mesh_lookup',{'query':'science','maxResults':None}),('pubmed.mesh_lookup',{'query':'science','offset':None}),('pubmed.mesh_lookup',{'query':'science','maxResults':6}),('pubmed.mesh_lookup',{'query':'science','maxResults':3.5}),('pubmed.mesh_lookup',{'query':'science','maxResults':True}),('pubmed.mesh_lookup',{'query':'science','offset':101}),('pubmed.convert_ids',{'ids':['PMC123'],'idType':'pmid'}),('pubmed.convert_ids',{'ids':['123\n'],'idType':'pmid'}),('pubmed.convert_ids',{'ids':['123','123'],'idType':'pmid'}),('pubmed.citation_metrics',{'pmids':['123'],'includeClinicalCitations':True}),('pubmed.citation_metrics',{'pmids':['123']*6}),('pubmed.citation_lookup',{'citations':[{'journal':'A','year':'2025','volume':'1','firstPage':'2','key':'caller'}]}),('pubmed.citation_lookup',{'citations':[{'journal':'A ','year':'2025','volume':'1','firstPage':'2'}]}),('pubmed.citation_lookup',{'citations':[{'journal':'A','year':'25','volume':'1','firstPage':'2'}]}),('pubmed.related_articles',{'pmid':'123','query':'science'}),('pubmed.related_articles',{'pmid':'123','relationship':'other'}),('pubmed.format_citation',{'pmids':['123'],'format':'bibtex'}),('pubmed.format_citation',{'pmids':['123','124','125','126'],'format':'apa'}),('europepmc.preprint_search',{'query':'science','sources':['MED']}),('europepmc.preprint_search',{'query':'science','cursorMark':'next'}),('pubmed.search_pmids',{'query':'science','summaryCount':5}),('pubmed.search_pmids',{'query':'science','sort':'author'}),('pubmed.search_pmids',{'query':'science','maxResults':100}),('pubmed.search_pmids',{'query':'science','author':'A'})]+[(r,{}) for r in sorted(ROUTES)]
class Contract(unittest.TestCase):
 def test_schema_and_runtime(self):
  e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError('network forbidden')))
  for r,a in POS:
   with self.subTest(r=r,a=a):
    s=e.describe(r)['input_schema'];Draft7Validator.check_schema(s);self.assertTrue(Draft7Validator(s).is_valid(a));self.assertEqual(s,PINS[r]['publicInputSchema']);self.assertNotEqual(s,PINS[r]['schema']);v=e.run(r,a,'plan');self.assertEqual(v['status'],'READY_TO_TEST');self.assertFalse(v['attempted'])
  for r,a in BAD:
   with self.subTest(r=r,a=a):
    self.assertFalse(Draft7Validator(PINS[r]['publicInputSchema']).is_valid(a));v=e.run(r,a,'plan');self.assertEqual(v['status'],'REFUSED');self.assertFalse(v['attempted'])
  with self.assertRaises(Refused):validate('pubmed.convert_ids',{'ids':['10.1234/A','10.1234/a'],'idType':'doi'})
if __name__=='__main__':unittest.main()
