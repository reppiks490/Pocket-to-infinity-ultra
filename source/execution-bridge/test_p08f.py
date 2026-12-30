import copy,unittest
from test_p08e import OBS,CUT
from pocket_executor import Executor,digest
EXPECTED=[{'id':str(i+1),'route':o['route'],'arguments':o['arguments']} for i,o in enumerate(OBS)]+[{'id':'5','route':'datacite.doi','arguments':{'doi':'10.14454/qdd3-ps68'}}]
COVERAGE={'cutoff':CUT,'expected':EXPECTED,'observations':OBS}
PAGE={'previous':copy.deepcopy(OBS[2]),'current':copy.deepcopy(OBS[2])}
class P08f(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail('network'))
 def invoke(self,route,a,status='EXECUTED'):
  out=self.e.run(route,a,'execute');self.assertEqual(out['status'],status,out);return out.get('result')
 def test_actual_coverage(self):
  r=self.invoke('research.retrieval_coverage',COVERAGE)
  self.assertEqual([x['status'] for x in r['requests']],['matching_hash_unknown_time']*4+['missing'])
  self.assertEqual(r['coverage']['expected'],5);self.assertEqual(r['coverage']['hash_match'],4);self.assertEqual(r['coverage']['before_supplied_cutoff'],0);self.assertFalse(r['authenticity_verified'])
 def test_conflict_duplicate_and_tamper(self):
  a=copy.deepcopy(COVERAGE);o=a['observations'][0];o['observed_at']=CUT;a['observations'].append(copy.deepcopy(o))
  conflict=copy.deepcopy(o);conflict['result']['records']['title']=['different synthetic metadata'];conflict['result_sha256']=digest(conflict['result']);a['observations'].append(conflict)
  a['observations'][1]['input_sha256']='f'*64
  a['observations'][2]['observed_at']='2026-12-28T17:00:01Z'
  r=self.invoke('research.retrieval_coverage',a);self.assertEqual([x['status'] for x in r['requests'][:3]],['conflicting_before_cutoff','hash_mismatch','matching_hash_after_cutoff']);self.assertEqual(r['requests'][0]['distinct_matching_result_hashes'],2);self.assertEqual(r['requests'][0]['duplicate_matching_observations'],1)
 def test_unexpected_and_duplicate_plan(self):
  a=copy.deepcopy(COVERAGE);a['expected']=a['expected'][:1];r=self.invoke('research.retrieval_coverage',a);self.assertEqual(r['unexpected_observation_indices'],[1,2,3])
  a['expected'].append({**a['expected'][0],'id':'different'});self.invoke('research.retrieval_coverage',a,'REFUSED')
 def test_empty(self):
  a=copy.deepcopy(COVERAGE);a['observations']=[];r=self.invoke('research.retrieval_coverage',a);self.assertEqual(r['coverage']['hash_match'],0)
 def test_actual_page_replay(self):
  r=self.invoke('research.citation_page_diff',PAGE);self.assertTrue(r['same_result_hash']);self.assertEqual(r['chronology'],'unknown_observation_time');self.assertEqual(r['only_current_page'],[]);self.assertFalse(r['retraction_inferred'])
 def test_changed_page_and_conflicting_duplicate(self):
  a=copy.deepcopy(PAGE);a['previous']['observed_at']='2026-12-28T16:59:59Z';a['current']['observed_at']=CUT
  p=a['current']['result'];p['records']=copy.deepcopy(p['records']);p['records'].reverse();p['records'][0]['title']='synthetic revision';p['records'][2]=copy.deepcopy(p['records'][0]);p['records'][2]['title']='synthetic duplicate conflict';a['current']['result_sha256']=digest(p)
  r=self.invoke('research.citation_page_diff',a);self.assertEqual(r['chronology'],'ordered_supplied_observation_times');self.assertFalse(r['same_result_hash']);self.assertTrue(r['only_previous_page']);self.assertTrue(r['changed_shared_ids']);self.assertTrue(r['current_conflicting_ids']);self.assertFalse(r['retraction_inferred'])
 def test_wrong_query_or_tamper(self):
  a={'previous':OBS[2],'current':OBS[3]};self.invoke('research.citation_page_diff',a,'REFUSED')
  a=copy.deepcopy(PAGE);a['current']['result_sha256']='0'*64;self.invoke('research.citation_page_diff',a,'REFUSED')
if __name__=='__main__':unittest.main()
