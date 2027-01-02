import unittest
import intent_retrieval as i
import intent_prefix as p
import intent_receipt as r
def row(n,name,state='declared'):return dict(id=n,name=name,aliases=[],description='',state=state)
class QueryRisk(unittest.TestCase):
    def test_blocked_precedence_retains_query_display_evidence(self):
        q='alpha\u202ebeta';rows=[row(1,q,'blocked')]
        for x in (i.rank(q,rows),i.prepare(rows).rank(q),p.prepare_prefix(rows).rank(q)):
            self.assertEqual(x['status'],'REVIEW_REQUIRED')
            self.assertEqual(x['query_display_review'],True)
            self.assertIsNone(x['suggested_id'])
    def test_ambiguous_query_display_control_exposed_even_if_top_names_clean(self):
        q='alpha\u202ebeta';rows=[row(1,'alpha beta'),row(2,'alpha.beta')]
        x=i.prepare(rows).rank(q,k=1)
        self.assertEqual(x['status'],'AMBIGUOUS')
        self.assertTrue(x['query_display_review'])
        self.assertFalse(x['invocation_authorized'])
        self.assertEqual(x['best_ties'],2)
    def test_receipt_replay_and_safe_query_unchanged(self):
        q='alpha\u202ebeta';rows=[row(1,q,'blocked')]
        a=r.capture(q,rows);self.assertTrue(a['result']['query_display_review'])
        self.assertEqual(r.verify(a,q,rows)['status'],'REPLAY_MATCHED')
        self.assertNotIn('query_display_review',i.rank('alpha',[row(1,'alpha','blocked')]))
