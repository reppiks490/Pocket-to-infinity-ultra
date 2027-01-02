"""Prefix top-k must retain review reasons across tied risk candidates."""
import unittest
import intent_prefix as p
import intent_receipt as r
def row(i,name,state="declared"):return dict(id=i,name=name,aliases=[],description="",state=state)
class PrefixRisk(unittest.TestCase):
    def test_display_control_in_unique_prefix_candidate(self):
        rows=[row(1,"fixture.readable\u202e")]
        result=p.prepare_prefix(rows).rank("read")
        self.assertEqual(result["status"],"PREFIX_REVIEW")
        self.assertEqual(result["best_candidate_review"]["display_control_ids"],1)
        self.assertIsNone(result["suggested_id"])
    def test_tied_blocked_hidden_beyond_top_k(self):
        rows=[row(1,"fixture.readable"),row(2,"fixture.reader","blocked"),row(3,"fixture.readiness","quarantined")]
        result=p.prepare_prefix(rows).rank("read",k=1)
        self.assertEqual(result["status"],"AMBIGUOUS")
        self.assertEqual(result["candidates"][0]["id"],1)
        self.assertEqual(result["best_candidate_review"]["nondeclared_state_ids"],2)
        self.assertFalse(result["invocation_authorized"])
    def test_clean_prefix_no_semantic_change_and_receipt_exact(self):
        rows=[row(1,"fixture.readable")];x=p.prepare_prefix(rows).rank("read")
        self.assertNotIn("best_candidate_review",x)
        rows=[row(1,"fixture.readable","unknown")]
        receipt=r.capture("read",rows,prefix_review=True)
        self.assertEqual(receipt["result"]["best_candidate_review"]["nondeclared_state_ids"],1)
        self.assertEqual(r.verify(receipt,"read",rows,prefix_review=True)["status"],"REPLAY_MATCHED")
