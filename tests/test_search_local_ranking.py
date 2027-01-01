"""First-party local manifest discovery ranks exact IDs before weaker hits."""
import random,unittest
from unittest.mock import patch
import pocket

class LocalRanking(unittest.TestCase):
    def search(self,query,tools):
        with patch.object(pocket.core,'manifest',return_value={'tools':tools}):
            return [x['name'] for x in pocket.local_rows(query)]
    def test_exact_identifier_not_hidden_by_manifest_order(self):
        tools=[{'id':'ultra.other','title':'ultra.fixture'}, {'id':'ultra.fixture.long','title':'Other'}, {'id':'ultra.fixture','title':'Fixture'}]
        self.assertEqual(self.search('ultra.fixture',tools),['ultra.fixture','ultra.fixture.long','ultra.other'])
    def test_multiword_retained_but_direct_id_ranks_first(self):
        tools=[{'id':'ultra.item','title':'Vector Matrix'}, {'id':'ultra.vector.matrix','title':'Compute'}, {'id':'ultra.vector','title':'Matrix'}]
        self.assertEqual(self.search('vector matrix',tools),['ultra.vector.matrix','ultra.vector','ultra.item'])
    def test_independent_rank_oracle_and_order_invariance(self):
        rng=random.Random(5202);tools=[{'id':f'ultra.{stem}.{i}', 'title':rng.choice(['vector matrix','VECTOR','Other','nothing'])} for i,stem in enumerate(rng.choices(['vector','matrix','mixed','vector_matrix','other'],k=80))]
        tools.append({'id':'ultra.vector','title':'Other'})
        for q in ('ultra.vector','ULTRA.VECTOR','vector matrix','vector','matrix','unknown'):
            words=q.casefold().split(); folded=q.casefold()
            def key(t):
                name=t['id'];ident=name.casefold();title=t['title'].casefold()
                if name==q:rank=0
                elif ident==folded:rank=1
                elif ident.startswith(folded):rank=2
                elif folded in ident:rank=3
                elif all(w in ident for w in words):rank=4
                elif any(w in ident for w in words):rank=5
                else:rank=6
                return rank,name
            expected=[t['id'] for t in sorted((t for t in tools if all(w in (t['id']+' '+t['title']).casefold() for w in words)),key=key)]
            rng.shuffle(tools);self.assertEqual(self.search(q,tools),expected)
    def test_browse_order_and_filter_unchanged(self):
        tools=[{'id':'ultra.z','title':'Z'},{'id':'ultra.a','title':'A'}]
        self.assertEqual(self.search('',tools),['ultra.z','ultra.a'])
        with patch.object(pocket.core,'manifest') as manifest:
            self.assertEqual(pocket.local_rows('a','remote'),[]);manifest.assert_not_called()
