"""Exact local rank receipts and duplicate-token work invariance."""
import random,unittest
from unittest.mock import patch
import pocket

class LocalRankReceipt(unittest.TestCase):
    def call(self,q,tools):
        with patch.object(pocket.core,'manifest',return_value={'tools':tools,'digest':'a'*64}):return pocket.local_rows(q)
    def test_explain_distinct_local_rank_tiers(self):
        tools=[{'id':'ultra.vector.matrix','title':'Other'},{'id':'ultra.vector','title':'Matrix'},{'id':'ultra.misc','title':'Vector Matrix'}]
        rows=self.call('vector matrix',tools)
        self.assertEqual([(r['name'],r['local_discovery_rank'],r['local_discovery_basis']) for r in rows],[('ultra.vector.matrix',4,'all_id_tokens'),('ultra.vector',5,'mixed_id_title_tokens'),('ultra.misc',6,'title_only_tokens')])
        self.assertTrue(all(r['selection_authority_verified'] is False for r in rows))
    def test_duplicate_tokens_do_not_change_rank_or_eligibility(self):
        rng=random.Random(7002);tools=[{'id':'ultra.'+rng.choice(['vector','matrix','other'])+'.'+str(i),'title':rng.choice(['vector matrix','VECTOR','Matrix','None'])}for i in range(250)]
        a=self.call('vector matrix',tools);b=self.call(' '.join(['vector','matrix']*250),tools)
        self.assertEqual(a,b)
    def test_exact_prefix_infix_casefold_and_browse(self):
        tools=[{'id':'ultra.x','title':'x'},{'id':'ultra.x.extra','title':'x'},{'id':'ultra.y','title':'ultra.x'}]
        self.assertEqual([r['local_discovery_basis'] for r in self.call('ultra.x',tools)],['exact_descriptor_id','descriptor_id_prefix','title_only_tokens'])
        self.assertEqual(self.call('ULTRA.X',tools)[0]['local_discovery_basis'],'casefold_exact_descriptor_id')
        self.assertTrue(all(r['local_discovery_rank'] is None and r['local_discovery_basis']=='browse' for r in self.call('',tools)))
