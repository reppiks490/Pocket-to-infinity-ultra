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
