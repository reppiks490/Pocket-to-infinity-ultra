import copy,json,unittest
from pathlib import Path
from pocket_executor import Executor,digest
from universe_rest import validate
from research_retrieval import compute
old=json.loads((Path(__file__).parent.parent/'p08-evidence/live-provider-receipts.json').read_text())
args=[{'doi':'10.1038/nature12373'},{'query':'DOI:10.1038/nature12373','limit':3},{'source':'MED','id':'23903748','limit':3},{'source':'MED','id':'23903748','limit':3}]
OBS=[{k:r[k] for k in ('route','result','input_sha256','result_sha256')}|{'arguments':a,'observed_at':None} for r,a in zip(old.values(),args)]
CUT='2026-12-28T17:00:00Z'
BIND={'cutoff':CUT,'observations':OBS}
CROSS={'results':[OBS[0]['result'],OBS[1]['result']]}
CITE={'results':[OBS[2]['result'],OBS[3]['result']]}
class P08e(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *a:self.fail('network'))
 def run_route(self,r,a):
  out=self.e.run(r,a,'execute');self.assertEqual(out['status'],'EXECUTED',out);return out['result']
 def test_historical_receipts(self):
  r=self.run_route('research.receipt_binding',BIND)
  self.assertEqual([x['integrity'] for x in r['observations']],['both_match']*4);self.assertEqual([x['time_relation'] for x in r['observations']],['unknown_observation_time']*4);self.assertFalse(r['authenticity_verified'])
 def test_tamper_and_cutoff(self):
  a=copy.deepcopy(BIND);a['observations'][0]['result_sha256']='0'*64;a['observations'][0]['observed_at']=CUT;a['observations'][1]['input_sha256']='f'*64;a['observations'][1]['observed_at']='2026-12-28T17:00:01Z'
  r=self.run_route('research.receipt_binding',a);self.assertEqual([x['integrity'] for x in r['observations'][:2]],['result_mismatch','input_mismatch']);self.assertEqual([x['time_relation'] for x in r['observations'][:2]],['at_or_before_cutoff','after_cutoff'])
 def test_source_spoof_wrong_shape(self):
  for path in ['source_url','source_provider','returned_count','DOI','observed_at']:
   a=copy.deepcopy(BIND);o=a['observations'][0]
   if path=='source_url':o['result'][path]='https://api.crossref.org/works/10.1000%2Fother'
   elif path=='source_provider':o['result'][path]='example.org'
   elif path=='returned_count':o['result'][path]=2
   elif path=='DOI':o['result']['records'][path]='10.1000/other'
   else:o[path]='2026-12-28'
   self.assertEqual(self.e.run('research.receipt_binding',a,'execute')['status'],'REFUSED')
 def test_crosswalk_actual_and_conflict(self):
  r=self.run_route('research.identity_crosswalk',CROSS);self.assertEqual([(x['doi'],x['pmid']) for x in r['links']],[('doi:10.1038/nature12373','pmid:23903748')]);self.assertFalse(r['identity_authenticated'])
  a=copy.deepcopy(CROSS);e=a['results'][1];o=copy.deepcopy(e['records'][0]);o['id']='23903749';e['records'].append(o);q=copy.deepcopy(o);q['doi']='10.1000/other';e['records'].append(q);e['returned_count']=3
  r=self.run_route('research.identity_crosswalk',a);self.assertEqual(len(r['links']),3);self.assertTrue(any('doi_to_multiple_pmids' in x['conflicts'] for x in r['links']));self.assertTrue(any('pmid_to_multiple_dois' in x['conflicts'] for x in r['links']))
 def test_citation_dedup(self):
  r=self.run_route('research.citation_witness',CITE);self.assertTrue(r['edges']);self.assertFalse(r['source_independence_verified']);a=copy.deepcopy(CITE);a['results'].append(a['results'][0]);v=self.run_route('research.citation_witness',a);self.assertEqual(len(v['edges']),len(r['edges']));self.assertTrue(any(x['duplicate_mentions'] for x in v['edges']))
  a={'results':[{'source_provider':'www.ebi.ac.uk','source_url':'https://www.ebi.ac.uk/europepmc/webservices/rest/MED/1/references','records':[{'source':'MED','id':'2'}],'returned_count':1},{'source_provider':'www.ebi.ac.uk','source_url':'https://www.ebi.ac.uk/europepmc/webservices/rest/MED/2/citations','records':[{'source':'MED','id':'1'}],'returned_count':1}]}
  v=self.run_route('research.citation_witness',a);self.assertEqual(v['edges'][0]['status'],'both_endpoint_views');self.assertEqual(v['edges'][0]['distinct_witnesses'],2)
if __name__=='__main__':unittest.main()
