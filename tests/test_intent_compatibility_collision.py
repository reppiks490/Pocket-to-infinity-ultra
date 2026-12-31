"""Compatibility-equivalent names are distinct identity but require review."""
import json
import unittest
import intent_retrieval as intent
import intent_prefix as prefix
import intent_receipt as receipt

def row(i,name,state="declared",aliases=()):
    return dict(id=i,name=name,aliases=list(aliases),description="",state=state)

class CompatibilityCollision(unittest.TestCase):
    def results(self,q,rows,k=1):
        yield intent.rank(q,rows,k=k)
        yield intent.prepare(rows).rank(q,k=k)
        yield prefix.prepare_prefix(rows).rank(q,k=k)

    def test_exact_spelling_does_not_hide_compatibility_names(self):
        for a,b in (("file","ﬁle"),("Tool","Ｔｏｏｌ"),("step 2","step ²"),("item IV","item Ⅳ")):
            for q in (a,b):
                for r in self.results(q,[row(1,a),row(2,b)]):
                    with self.subTest(q=q):
                        self.assertEqual(r["status"],"COMPATIBILITY_NAME_REVIEW_REQUIRED")
                        self.assertEqual(r["compatibility_name_matches"],2)
                        self.assertIsNone(r["suggested_id"])
                        self.assertEqual(r["candidates"][0]["reason"],"exact_name")
                        self.assertFalse(r["invocation_authorized"])

    def test_blocked_sibling_before_truncation_and_precedence(self):
        rows=[row(1,"file"),row(2,"ﬁle","quarantined")]
        for r in self.results("file",rows,k=1):
            self.assertEqual(r["status"],"COMPATIBILITY_NAME_REVIEW_REQUIRED")
            self.assertEqual(len(r["candidates"]),1)
        for r in self.results("ﬁle",rows):
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
        for r in self.results("file",[row(1,"file",aliases=["x\u202e"]),row(2,"ﬁle")]):
            self.assertEqual(r["status"],"DISPLAY_REVIEW_REQUIRED")
        for r in self.results("café",[row(1,"café"),row(2,"cafe\u0301"),row(3,"ｃａｆé")]):
            self.assertEqual(r["status"],"CANONICAL_NAME_REVIEW_REQUIRED")

    def test_case_distinctions_and_explicit_unique_alias_still_work(self):
        for r in self.results("File",[row(1,"File"),row(2,"file","blocked")]):
            self.assertEqual(r["suggested_id"],1)
        for r in self.results("unique alias",[row(1,"file",aliases=["unique alias"]),row(2,"ﬁle")]):
            self.assertEqual(r["suggested_id"],1)
        for r in self.results("Ｔｏｏｌ",[row(1,"Ｔｏｏｌ")]):
            self.assertEqual(r["suggested_id"],1)

    def test_prior_receipt_rejects_without_changing_snapshot(self):
        rows=[row(1,"file"),row(2,"ﬁle","blocked")]
        old=json.loads('{"invocation_authorized":false,"k":1,"prefix_review":false,"query_sha256":"3b9c358f36f0a31b6ad3e14f309c7cf198ac9246e8316f9ce543d5b19ac02b80","result":{"best_ties":1,"candidates":[{"declared_state":"declared","id":1,"reason":"exact_name","score":0}],"invocation_authorized":false,"scope":"advisory_supplied_descriptors_only","status":"DISCOVERY_ONLY","suggested_id":1},"result_sha256":"eecade0fadc6a70f1bda113226f1d2d1bec065470821c0761b2ef5acd5e8711c","schema":"pocket.intent-review/1","scope":"synthetic_advisory_replay_only","snapshot_sha256":"26478a212651bb920e817336b7b52f78cbb857afd8328d55ad2b2ce0fa508f84","source_authenticity_verified":false}')
        new=receipt.capture("file",rows,k=1)
        self.assertEqual(old["snapshot_sha256"],new["snapshot_sha256"])
        self.assertEqual(receipt.verify(old,"file",rows,k=1)["reason"],"RESULT_MISMATCH")
        self.assertEqual(receipt.verify(new,"file",rows,k=1)["status"],"REPLAY_MATCHED")
