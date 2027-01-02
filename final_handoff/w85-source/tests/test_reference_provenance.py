"""Synthetic .invalid locators only; no fetching, license or permission grant."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import reference_provenance as r

def row(id,url,family="kit",version="1.0",state="unknown",evidence=None):
    return {"id":id,"url":url,"family":family,"version":version,"license_state":state,"evidence_sha256":evidence}

class ReferenceProvenance(unittest.TestCase):
    def test_normalization_duplicate_not_authority(self):
        rows=[row("r1","HTTPS://EXAMPLE.invalid:443/a/%7e"),row("r2","https://example.invalid/a/~",family="other")]
        v=r.report(rows,"a"*40)
        self.assertEqual(v["normalized_url_collision_groups"],1)
        self.assertEqual(v["cross_family_url_collision_groups"],1)
        self.assertFalse(v["reuse_authorized"])
        self.assertFalse(v["fetch_authorized"])
        self.assertNotIn("example.invalid",repr(v))
    def test_reserved_slash_and_case_not_collapsed(self):
        rows=[row("r1","https://example.invalid/a%2Fb"),row("r2","https://example.invalid/a/b"),
              row("r3","https://example.invalid/A/b")]
        self.assertEqual(r.report(rows,"a"*40)["normalized_url_collision_groups"],0)
    def test_secrets_or_nonfixture_urls_not_consumed(self):
        for url in ("https://user@example.invalid/a","https://example.invalid/a?x=private",
                    "https://example.invalid/a#fragment","https://real.example.com/a",
                    "https://example.invalid/%2e%2e/a","https://example.invalid/%GG","https://example.invalid/a\t"):
            with self.subTest(url=url),self.assertRaises(ValueError):r.report([row("r1",url)],"a"*40)
    def test_license_and_evidence_unknowns_preserved(self):
        rows=[row("r1","https://example.invalid/a",state="missing",version=None),
              row("r2","https://example.invalid/b",state="expired"),
              row("r3","https://example.invalid/c",state="declared",evidence="b"*64)]
        v=r.report(rows,"a"*40)
        self.assertEqual(v["license_states"]["missing"],1)
        self.assertEqual(v["license_states"]["expired"],1)
        self.assertEqual(v["license_states"]["declared"],1)
        self.assertEqual(v["missing_version_rows"],1)
        self.assertEqual(v["missing_evidence_rows"],2)
        self.assertFalse(v["reuse_authorized"])
    def test_version_delta_and_spelling_change(self):
        before=[row("r1","HTTPS://EXAMPLE.invalid:443/a/%7e"),row("r2","https://example.invalid/b"),
                row("r3","https://example.invalid/c"),row("r4","https://example.invalid/d")]
        after=[row("r1","https://example.invalid/a/~",version="2.0"),
               row("r2","https://example.invalid/b",state="expired",evidence="b"*64),
               row("r3","https://example.invalid/changed",family="different"),
               row("r5","https://example.invalid/new")]
        v=r.compare(before,after,"a"*40,"b"*40)
        self.assertEqual(v["delta"],{"added_ids":1,"removed_ids":1,"family_changed":1,
                         "normalized_url_changed":1,"url_spelling_only_changed":1,"version_changed":1,
                         "license_state_changed":1,"evidence_changed":1})
        self.assertFalse(v["reuse_authorized"])
    def test_invalid_and_duplicate_id_refused(self):
        a=row("r1","https://example.invalid/a")
        for rows in ([a,a],[dict(a,id=True)],[dict(a,license_state="approved")],[dict(a,evidence_sha256="bad")]):
            with self.assertRaises(ValueError):r.report(rows,"a"*40)
    def test_order_invariance_source_claim_binding(self):
        rows=[row("r1","https://example.invalid/a"),row("r2","https://example.invalid/b")]
        a=r.report(rows,"a"*40);b=r.report(rows[::-1],"a"*40)
        self.assertEqual(a,b)
        self.assertNotEqual(a["source_bound_sha256"],r.report(rows,"b"*40)["source_bound_sha256"])
