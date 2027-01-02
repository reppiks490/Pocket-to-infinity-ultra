"""A plan-shaped review is not exact caller-bound replay evidence."""
import copy,unittest
import review_binding as b
import review_workflow as w
from test_review_workflow import fixture
class ReviewBoundReplay(unittest.TestCase):
    def test_equal_discovery_different_query_requires_new_binding(self):
        a=fixture();c=fixture();c["query"]="fixture.table_summary"
        self.assertEqual(w.review(**a),w.review(**c))
        r=b.capture(**a)
        self.assertEqual(b.verify(r,**a)["status"],"REPLAY_MATCHED")
        self.assertEqual(b.verify(r,**c)["reason"],"QUERY_CHANGED")
    def test_shape_valid_but_hash_swapped_or_mutated_receipt_refused(self):
        f=fixture();r=b.capture(**f)
        for bad in (dict(r,result_sha256="0"*64),dict(r,result=dict(r["result"],selected_id=2)),dict(r,result=dict(r["result"],execution_authorized=True))):
            self.assertEqual(b.verify(bad,**f)["status"],"REFUSED")
        stale=copy.deepcopy(f);stale["raw"]='{"count":2}'
        self.assertEqual(b.verify(r,**stale)["status"],"REFUSED")
        self.assertFalse(b.verify(r,**f)["execution_authorized"])
    def test_refusal_not_certified_as_plan(self):
        f=fixture();f["context"]["permission"]="unknown"
        r=b.capture(**f)
        self.assertEqual(r["result"]["status"],"REVIEW")
        v=b.verify(r,**f)
        self.assertEqual(v["status"],"REPLAY_MATCHED")
        self.assertEqual(v["replayed_status"],"REVIEW")
        self.assertFalse(v["invocation_authorized"])
