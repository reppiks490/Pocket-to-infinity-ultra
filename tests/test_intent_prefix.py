"""Held-out prefix discovery; never a route recommendation or authority."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import intent_prefix as prefix
import intent_retrieval as intent

ROWS=[
 {"id":1,"name":"report.summary","aliases":["document brief"],"description":"concise overview","state":"declared"},
 {"id":2,"name":"image.resize","aliases":["scale raster"],"description":"dimensions and aspect","state":"declared"},
 {"id":3,"name":"table.merge","aliases":["combine datasets"],"description":"join rows","state":"declared"},
 {"id":4,"name":"direct.blocked","aliases":["blocked"],"description":"review only","state":"blocked"},
 {"id":5,"name":"direct.blocked.extra","aliases":[],"description":"other","state":"declared"},
]
class Prefix(unittest.TestCase):
    def setUp(self):self.index=prefix.prepare_prefix(ROWS)
    def test_targeted_heldout_recall_gain(self):
        cases=[("summ",{1}),("docu bri",{1}),("resi",{2}),("scale rast",{2}),("comb data",{3})]
        for q,oracle in cases:
            self.assertEqual(intent.rank(q,ROWS)["candidates"],[])
            r=self.index.rank(q,k=3)
            self.assertEqual({x["id"] for x in r["candidates"]},oracle)
            self.assertIsNone(r["suggested_id"])
            self.assertFalse(r["invocation_authorized"])
            self.assertEqual(r["status"],"PREFIX_REVIEW")
    def test_direct_blocked_candidate_never_falls_back(self):
        q="direct.blocked"
        self.assertEqual(self.index.rank(q),intent.rank(q,ROWS))
        self.assertEqual(self.index.rank(q)["status"],"REVIEW_REQUIRED")
    def test_prefix_tie_does_not_choose_route(self):
        r=self.index.rank("dire")
        self.assertEqual(r["status"],"AMBIGUOUS")
        self.assertIsNone(r["suggested_id"])
        self.assertEqual(r["best_ties"],2)
    def test_missing_and_too_short(self):
        self.assertEqual(self.index.rank("not present")["status"],"NO_MATCH")
        r=self.index.rank("re")
        self.assertEqual(r["status"],"PREFIX_TOO_SHORT")
        self.assertEqual(r["candidates"],[])
    def test_broad_expansion_refuses_without_partial_results(self):
        from unittest.mock import patch
        rows=[dict(ROWS[0],id=i,name=f"item{i}",aliases=[],description="") for i in range(20)]
        with patch.object(prefix,"MAX_PREFIX_EXPANSIONS",5):
            r=prefix.prepare_prefix(rows).rank("item")
        self.assertEqual(r["status"],"PREFIX_TOO_BROAD")
        self.assertEqual(r["candidates"],[])
    def test_single_common_posting_also_bounded(self):
        rows=[{"id":i,"name":f"item{i}","aliases":[],"description":"shared","state":"declared"} for i in range(300)]
        r=prefix.prepare_prefix(rows).rank("sha")
        self.assertEqual(r["status"],"PREFIX_TOO_BROAD")
        self.assertEqual(r["candidates"],[])
    def test_no_stitching_across_aliases_or_reusing_one_token(self):
        rows=[{"id":1,"name":"word","aliases":["alpha","beta"],"description":"","state":"declared"},
              {"id":2,"name":"summary","aliases":[],"description":"","state":"declared"}]
        idx=prefix.prepare_prefix(rows)
        self.assertEqual(idx.rank("alp bet")["status"],"NO_MATCH")
        self.assertEqual(idx.rank("sum summ")["status"],"NO_MATCH")
    def test_order_invariance_and_invalid_query(self):
        self.assertEqual(self.index.rank("dire"),prefix.prepare_prefix(ROWS[::-1]).rank("dire"))
        with self.assertRaises(ValueError):self.index.rank(chr(0xd800))
