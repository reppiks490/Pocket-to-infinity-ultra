"""Exact-name preference must not hide a distinct exact alias claimant."""
import unittest
import intent_retrieval as m
import intent_prefix as p
import intent_receipt as receipt
def row(i,name,aliases=(),state="declared"):
    return dict(id=i,name=name,aliases=list(aliases),description="",state=state)
class CrossRole(unittest.TestCase):
    def results(self,q,rows,k=1):
        return [m.rank(q,rows,k=k),m.prepare(rows).rank(q,k=k),p.prepare_prefix(rows).rank(q,k=k)]
    def test_cross_role_conflict_before_top_k(self):
        for rows in ([row(1,"fixture.read"),row(2,"other",["fixture.read"])],
                     [row(1,"invoice"),row(2,"other",["INVOICE"],"blocked")]):
            q=rows[0]["name"]
            for i,r in enumerate(self.results(q,rows)):
                with self.subTest(query=q,surface=i):
                    self.assertEqual(r["status"],"ALIAS_NAME_REVIEW_REQUIRED")
                    self.assertEqual(r["exact_name_alias_claimant_ids"],2)
                    self.assertEqual(r["candidates"][0]["reason"],"exact_name")
                    self.assertIsNone(r["suggested_id"]);self.assertFalse(r["invocation_authorized"])
    def test_self_alias_not_cross_identity_conflict(self):
        rows=[row(1,"fixture.read",["fixture.read","FIXTURE.READ"]),row(2,"other")]
        for r in self.results("fixture.read",rows):
            self.assertEqual(r["status"],"DISCOVERY_ONLY");self.assertEqual(r["suggested_id"],1)
    def test_blocked_top_and_alias_only_tie_precedence(self):
        for r in self.results("fixture.read",[row(1,"fixture.read",state="blocked"),row(2,"other",["fixture.read"])]):
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
        for r in self.results("shared",[row(1,"one",["shared"]),row(2,"two",["shared"])]):
            self.assertEqual(r["status"],"AMBIGUOUS")
