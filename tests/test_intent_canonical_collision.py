"""Keep distinct stored names, abstain on canonical Unicode collisions."""
import unittest
import intent_retrieval as intent
import intent_prefix as prefix
import intent_receipt as receipt

def row(i,name,state="declared",aliases=()):
    return dict(id=i,name=name,aliases=list(aliases),description="",state=state)
class CanonicalCollision(unittest.TestCase):
    def results(self,q,rows,k=1):
        yield intent.rank(q,rows,k=k)
        yield intent.prepare(rows).rank(q,k=k)
        yield prefix.prepare_prefix(rows).rank(q,k=k)
    def test_canonical_equivalent_names_require_review_without_merging_identity(self):
        for a,b in (("café","cafe\u0301"),("가","\u1100\u1161"),("Ångstrom","A\u030Angstrom")):
            rows=[row(1,a),row(2,b)]
            for q in (a,b):
                for r in self.results(q,rows):
                    self.assertEqual(r["status"],"CANONICAL_NAME_REVIEW_REQUIRED")
                    self.assertEqual(r["canonical_name_matches"],2)
                    self.assertIsNone(r["suggested_id"])
                    self.assertFalse(r["invocation_authorized"])
                    self.assertEqual(r["best_ties"],1)
                    self.assertEqual(r["candidates"][0]["reason"],"exact_name")
    def test_blocked_equivalent_sibling_is_not_hidden_by_exact_raw_preference(self):
        rows=[row(1,"café"),row(2,"cafe\u0301","blocked")]
        for r in self.results("café",rows,k=2):
            self.assertEqual(r["status"],"CANONICAL_NAME_REVIEW_REQUIRED")
            self.assertEqual([c["id"] for c in r["candidates"]],[1,2])
            self.assertEqual(r["candidates"][1]["declared_state"],"blocked")
        for r in self.results("cafe\u0301",rows):
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
    def test_nfc_distinct_case_preference_unique_literal_and_alias_unchanged(self):
        rows=[row(1,"Café",aliases=["unique alias"]),row(2,"café","blocked")]
        for r in self.results("Café",rows):
            self.assertEqual(r["status"],"DISCOVERY_ONLY");self.assertEqual(r["suggested_id"],1)
        for r in self.results("unique alias",rows):
            self.assertEqual(r["status"],"DISCOVERY_ONLY");self.assertEqual(r["suggested_id"],1)
        for r in self.results("unique", [row(1,"unique")]):
            self.assertEqual(r["status"],"DISCOVERY_ONLY")
    def test_exact_duplicate_and_display_precedence_remain(self):
        for r in self.results("café",[row(1,"café"),row(2,"café")]):
            self.assertEqual(r["status"],"AMBIGUOUS");self.assertIsNone(r["suggested_id"])
        for r in self.results("café",[row(1,"café",aliases=["x\u202e"]),row(2,"cafe\u0301")]):
            self.assertEqual(r["status"],"DISPLAY_REVIEW_REQUIRED");self.assertIsNone(r["suggested_id"])

    def test_historical_exact_suggestion_receipt_refuses_on_same_snapshot(self):
        rows=[row(1,"café"),row(2,"cafe\u0301","blocked")]
        prior={"invocation_authorized":False,"k":1,"prefix_review":False,
               "query_sha256":"850f7dc43910ff890f8879c0ed26fe697c93a067ad93a7d50f466a7028a9bf4e",
               "result":{"best_ties":1,"candidates":[{"declared_state":"declared","id":1,"reason":"exact_name","score":0}],
                         "invocation_authorized":False,"scope":"advisory_supplied_descriptors_only","status":"DISCOVERY_ONLY","suggested_id":1},
               "result_sha256":"eecade0fadc6a70f1bda113226f1d2d1bec065470821c0761b2ef5acd5e8711c",
               "schema":"pocket.intent-review/1","scope":"synthetic_advisory_replay_only",
               "snapshot_sha256":"7e79d6248f98f49728f1bb1db5a0c9ad72986eb120baec82b7ccb478d32587ad","source_authenticity_verified":False}
        current=receipt.capture("café",rows,k=1)
        self.assertEqual(current["snapshot_sha256"],prior["snapshot_sha256"])
        self.assertEqual(receipt.verify(prior,"café",rows,k=1)["reason"],"RESULT_MISMATCH")
        self.assertEqual(receipt.verify(current,"café",rows,k=1)["status"],"REPLAY_MATCHED")
