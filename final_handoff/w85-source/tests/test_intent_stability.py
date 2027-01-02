import unittest,itertools
from intent_stability import compare
from intent_retrieval import prepare
from intent_prefix import prepare_prefix
def row(i,name,aliases=(),state='declared'):
    return {'id':i,'name':name,'aliases':list(aliases),'description':'','state':state}
class Stability(unittest.TestCase):
    def test_agreement_is_advisory_only(self):
        r=compare(['spectral filter','spectrum filter'],[row(1,'spectral filter',['spectrum filter'])])
        self.assertEqual((r['status'],r['consistent_descriptor_id']),('CONSISTENT_ADVISORY_DISCOVERY',1))
        self.assertFalse(r['invocation_authorized']);self.assertFalse(r['semantic_equivalence_verified'])
    def test_conflict_hidden_by_top_one(self):
        d=[row(1,'spectral filter'),row(2,'spectrum filter')]
        r=compare(['spectral filter','spectrum filter'],d,k=1)
        self.assertEqual((r['status'],r['consistent_descriptor_id'],r['distinct_suggestions']),('DISAGREEMENT',None,2))
    def test_any_abstention_blocks_consensus(self):
        d=[row(1,'spectral filter'),row(2,'spectral fit',state='blocked')]
        for q in ('unknown phrase','spectral fit','spectra filt','spectral'):
            r=compare(['spectral filter',q],d,prefix_review=True)
            self.assertEqual(r['status'],'ABSTENTION');self.assertIsNone(r['consistent_descriptor_id'])
    def test_exact_query_snapshot_binds_changes(self):
        d=[row(1,'spectral filter',['spectrum filter'])]
        a=compare(['spectral filter','spectrum filter'],d)
        b=compare(['spectrum filter','spectral filter'],d)
        self.assertNotEqual(a['query_sequence_sha256'],b['query_sequence_sha256'])
        d[0]['state']='blocked'
        c=compare(['spectral filter','spectrum filter'],d)
        self.assertNotEqual(a['snapshot_sha256'],c['snapshot_sha256'])
        self.assertEqual(c['status'],'ABSTENTION')
    def test_ordinary_queries_and_limits(self):
        for q in ([],['repeat','repeat'],['query']*33,['x','\x00'],['ok',False]):
            with self.assertRaises(ValueError):compare(q,[])
        for kw in ({'k':True},{'prefix_review':1}):
            with self.assertRaises(ValueError):compare(['query','query 2'],[],**kw)
    def test_independent_prepared_index_oracle(self):
        d=[row(1,'red apple',['ruby fruit']),row(2,'blue berry',['azure fruit']),row(3,'red berry',state='blocked')]
        words=['red apple','ruby fruit','blue berry','blue','red','unknown','azure fruit','red berry','blu ber','RED APPLE']
        checks=0
        for mode in (False,True):
            idx=prepare_prefix(d) if mode else prepare(d)
            for pair in itertools.permutations(words,2):
                outcomes=[idx.rank(q,k=1) for q in pair]
                ids=[x['suggested_id'] for x in outcomes]
                verdict='ABSTENTION' if None in ids else 'DISAGREEMENT' if ids[0]!=ids[1] else 'CONSISTENT_ADVISORY_DISCOVERY'
                got=compare(list(pair),d,k=1,prefix_review=mode)
                self.assertEqual(got['status'],verdict);self.assertEqual(got['consistent_descriptor_id'],ids[0] if verdict=='CONSISTENT_ADVISORY_DISCOVERY' else None)
                checks+=1
        self.assertEqual(checks,180)
