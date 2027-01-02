"""Casefold-only expansion collisions warrant review without conflating ordinary case."""
import copy,random,unittest
import intent_retrieval as m
import intent_prefix as p
import intent_receipt as r

def row(i,name,state='declared',aliases=()):return dict(id=i,name=name,aliases=list(aliases),description='',state=state)
class CasefoldCollision(unittest.TestCase):
    def test_distinct_unicode_fold_claimants_across_surfaces(self):
        rng=random.Random(5302)
        for a,b in (('Straße','STRASSE'),('οσ','ος'),('Maße','Masse')):
            for _ in range(12):
                i,j=rng.sample(range(100),2);rows=[row(i,a),row(j,b),row(101,'elsewhere')];rng.shuffle(rows)
                for query,expected in ((a,i),(b,j)):
                    for result in (m.rank(query,rows,k=1),m.prepare(rows).rank(query,k=1),p.prepare_prefix(rows).rank(query,k=1)):
                        self.assertEqual(result['status'],'CASEFOLD_NAME_REVIEW_REQUIRED');self.assertEqual(result['casefold_name_matches'],2);self.assertEqual(result['candidates'][0]['id'],expected);self.assertIsNone(result['suggested_id']);self.assertFalse(result['invocation_authorized'])
    def test_existing_precedence_and_case_distinctions(self):
        self.assertEqual(m.rank('File',[row(1,'File'),row(2,'file','blocked')])['suggested_id'],1)
        self.assertEqual(m.rank('Straße',[row(1,'Straße','blocked'),row(2,'STRASSE')])['status'],'REVIEW_REQUIRED')
        self.assertEqual(m.rank('Straße',[row(1,'Straße'),row(2,'STRASSE'),row(3,'other',aliases=['Straße'])])['status'],'ALIAS_NAME_REVIEW_REQUIRED')
        self.assertEqual(m.rank('file',[row(1,'file'),row(2,'ﬁle')])['status'],'COMPATIBILITY_NAME_REVIEW_REQUIRED')
    def test_replay_binds_review_result(self):
        rows=[row(1,'Straße'),row(2,'STRASSE')];x=r.capture('Straße',rows,k=1)
        self.assertEqual(r.verify(x,'Straße',rows,k=1)['status'],'REPLAY_MATCHED')
        altered=copy.deepcopy(x);altered['result']['status']='DISCOVERY_ONLY';altered['result']['suggested_id']=1
        self.assertEqual(r.verify(altered,'Straße',rows,k=1)['reason'],'RESULT_MISMATCH')
