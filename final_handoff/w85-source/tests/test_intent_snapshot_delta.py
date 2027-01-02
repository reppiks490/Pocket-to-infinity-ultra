import copy,random,unittest,hashlib
from intent_snapshot_delta import compare
from intent_retrieval import prepare
from test_intent_stability import row
class SnapshotDelta(unittest.TestCase):
    def result(self,q,a,b):return compare([q],a,b,k=1)['observations'][0]
    def test_same_id_different_descriptor(self):
        a=[row(1,'table summary',['summary'])];b=[row(1,'chart summary',['summary'])]
        self.assertEqual(self.result('summary',a,b)['classification'],'SAME_ID_NAME_CHANGED')
        b=[row(1,'table summary',['summary','table overview'])]
        self.assertEqual(self.result('summary',a,b)['classification'],'SAME_ID_METADATA_CHANGED')
    def test_changed_id_same_name_not_remap(self):
        a=[row(1,'table summary')];b=[row(2,'table summary')]
        z=self.result('table summary',a,b)
        self.assertEqual(z['classification'],'SAME_NAME_DIFFERENT_ID')
        r=compare(['table summary'],a,b)
        self.assertFalse(r['automatic_remap_authorized']);self.assertFalse(r['invocation_authorized'])
    def test_before_after_abstentions(self):
        a=[row(1,'table summary')];b=[row(1,'table summary',state='blocked')]
        self.assertEqual(self.result('table summary',a,b)['classification'],'LOST_ADVISORY_SUGGESTION')
        self.assertEqual(self.result('table summary',b,a)['classification'],'NEW_ADVISORY_SUGGESTION')
        self.assertEqual(self.result('nothing',a,b)['classification'],'ABSTENTION_RESULT_MATCHED')
    def test_exact_same_descriptor_result_changed(self):
        a=[row(1,'table summary')];b=[row(1,'table summary'),row(2,'summary table')]
        self.assertEqual(self.result('table summary',a,b)['classification'],'SAME_DESCRIPTOR_RESULT_MATCHED')
        r=compare(['table summary'],a,b,k=2)
        self.assertEqual(r['observations'][0]['classification'],'SAME_DESCRIPTOR_RESULT_CHANGED')
        self.assertTrue(r['snapshot_changed'])
    def test_invalid_queries_before_prepare(self):
        from unittest.mock import patch
        for queries in ([],['x','x'],['x',False],['x']*33):
            with patch('intent_snapshot_delta.intent.prepare',side_effect=AssertionError('do not prepare')):
                with self.assertRaises(ValueError):compare(queries,[],[])
    def test_ordinal_input_and_hashes(self):
        a=[row(2,'other'),row(1,'table summary',['X','summary'])];b=[dict(a[1],aliases=['summary','X']),a[0]]
        r=compare(['table summary','other'],a,b)
        self.assertFalse(r['snapshot_changed'])
        self.assertEqual(r['observations'][0]['query_sha256'],hashlib.sha256(b'table summary').hexdigest())
        self.assertEqual(r['counts']['SAME_DESCRIPTOR_RESULT_MATCHED'],2)
        self.assertNotEqual(r['query_sequence_sha256'],compare(['other','table summary'],a,b)['query_sequence_sha256'])
    def test_independent_oracle(self):
        rng=random.Random(84023);names=['red apple','green apple','blue berry','red berry'];queries=['red apple','red','blue','green','fruit','other']
        for _ in range(300):
            a=[row(i,n,['fruit',n+' alias'],rng.choice(['declared','blocked'])) for i,n in enumerate(names)]
            b=copy.deepcopy(a);i=rng.randrange(4);b[i]['state']=rng.choice(['declared','blocked']);b[i]['name']=rng.choice(names);b[i]['id']+=rng.choice([0,10]);b[i]['description']=rng.choice(['','fruit'])
            q=rng.choice(queries);z=self.result(q,a,b)
            old=prepare(a).rank(q,k=1);new=prepare(b).rank(q,k=1);x,y=old['suggested_id'],new['suggested_id']
            if x is None and y is None:expected='ABSTENTION_RESULT_MATCHED' if old==new else 'ABSTENTION_RESULT_CHANGED'
            elif x is None:expected='NEW_ADVISORY_SUGGESTION'
            elif y is None:expected='LOST_ADVISORY_SUGGESTION'
            else:
                aa=next(v for v in a if v['id']==x);bb=next(v for v in b if v['id']==y)
                if x!=y:expected='SAME_NAME_DIFFERENT_ID' if aa['name']==bb['name'] else 'DIFFERENT_ID_AND_NAME'
                elif aa['name']!=bb['name']:expected='SAME_ID_NAME_CHANGED'
                elif aa!=bb:expected='SAME_ID_METADATA_CHANGED'
                else:expected='SAME_DESCRIPTOR_RESULT_MATCHED' if old==new else 'SAME_DESCRIPTOR_RESULT_CHANGED'
            self.assertEqual(z['classification'],expected)
