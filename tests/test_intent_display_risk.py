"""Advisory abstention for explicit display-affecting format controls."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import intent_retrieval as intent
import intent_prefix as prefix

def row(idx,name,aliases=(),description="",state="declared"):
    return {"id":idx,"name":name,"aliases":list(aliases),"description":description,"state":state}

class DisplayRisk(unittest.TestCase):
    def results(self,query,rows):
        return (intent.rank(query,rows),intent.prepare(rows).rank(query),prefix.prepare_prefix(rows).rank(query))
    def assert_review(self,query,rows):
        for result in self.results(query,rows):
            self.assertEqual(result["status"],"DISPLAY_REVIEW_REQUIRED")
            self.assertIsNone(result["suggested_id"])
            self.assertIs(result["invocation_authorized"],False)
    def test_exact_risky_query_never_suggests(self):
        for ch in ("\u202e","\u2066","\u200b","\ufeff","\u061c"):
            with self.subTest(cp=ord(ch)):
                name="alpha"+ch+"beta"
                self.assert_review(name,[row(1,name)])
    def test_safe_alias_of_risky_name_requires_review(self):
        self.assert_review("clean alias",[row(1,"clean\u202e label",["clean alias"])])
    def test_risky_alias_or_description_requires_review_even_on_exact_name(self):
        for data in (row(1,"normal",["unsafe\u2069"]),row(1,"normal",description="text\u200f")):
            self.assert_review("normal",[data])
    def test_risky_unknown_query_does_not_trigger_prefix(self):
        self.assert_review("calcu\u200b land",[row(1,"calculation landscape")])
    def test_safe_top_is_not_blocked_by_unrelated_risky_lower_result(self):
        for r in self.results("alpha",[row(1,"alpha"),row(2,"omega\u202e",description="alpha")]):
            self.assertEqual(r["status"],"DISCOVERY_ONLY");self.assertEqual(r["suggested_id"],1)
    def test_existing_blocked_and_ambiguous_precedence_remains(self):
        for r in self.results("alpha",[row(1,"alpha",["x\u202e"],state="blocked")]):
            self.assertEqual(r["status"],"REVIEW_REQUIRED");self.assertIsNone(r["suggested_id"])
        for r in self.results("alpha",[row(1,"alpha",["x\u202e"]),row(2,"alpha")]):
            self.assertEqual(r["status"],"AMBIGUOUS");self.assertIsNone(r["suggested_id"])
    def test_language_joiners_and_ordinary_unicode_are_not_blanket_blocked(self):
        for name in ("پژوهش\u200cداده","Café","آزمایش","scientist\u200d🧪","tool\ufe0f"):
            with self.subTest(name=name):
                for r in self.results(name,[row(1,name)]):
                    self.assertEqual(r["status"],"DISCOVERY_ONLY");self.assertEqual(r["suggested_id"],1)

    def test_unicode_line_and_paragraph_separators_never_suggest(self):
        for ch in ("\u2028","\u2029"):
            with self.subTest(cp=ord(ch)):
                name="alpha"+ch+"beta"
                self.assert_review(name,[row(1,name)])
                self.assert_review("clean alias",[row(1,name,["clean alias"])])
                self.assert_review("normal",[row(1,"normal",description="alpha"+ch+"beta")])

    def test_separator_in_unknown_query_requires_review_before_prefix(self):
        for ch in ("\u2028","\u2029"):
            self.assert_review("calcu"+ch+"land",[row(1,"calculation landscape")])

    def test_ordinary_nonbreaking_spaces_remain_discoverable(self):
        for ch in ("\u00a0","\u202f"):
            name="alpha"+ch+"beta"
            for r in self.results(name,[row(1,name)]):
                self.assertEqual(r["status"],"DISCOVERY_ONLY")
                self.assertEqual(r["suggested_id"],1)

    def test_old_separator_suggestion_receipt_does_not_replay(self):
        import intent_receipt as receipt
        name="alpha\u2028beta";rows=[row(1,name)]
        # Exact prior receipt captured from the unchanged historical snapshot.
        old={"schema":"pocket.intent-review/1","scope":"synthetic_advisory_replay_only",
             "snapshot_sha256":"a3846f9ca6267d08cf27ebb90cc27e8b3a6f74aed7d9c522817581a20e99118d",
             "query_sha256":"2a3cbecbbc1fd52bbc55b909afb6cf3fab80ade69ce0d314498de263f6b875a1",
             "k":10,"prefix_review":False,
             "result_sha256":"eecade0fadc6a70f1bda113226f1d2d1bec065470821c0761b2ef5acd5e8711c",
             "result":{"status":"DISCOVERY_ONLY","suggested_id":1,"best_ties":1,
                       "candidates":[{"id":1,"score":0,"reason":"exact_name","declared_state":"declared"}],
                       "invocation_authorized":False,"scope":"advisory_supplied_descriptors_only"},
             "invocation_authorized":False,"source_authenticity_verified":False}
        current=receipt.capture(name,rows)
        self.assertEqual(current["snapshot_sha256"],old["snapshot_sha256"])
        self.assertEqual(receipt.verify(old,name,rows)["reason"],"RESULT_MISMATCH")
        self.assertEqual(receipt.verify(current,name,rows)["status"],"REPLAY_MATCHED")
