"""Different supplied URL-group labels are not deduplication authority."""
import unittest
import reference_provenance as r
from test_reference_provenance import row

class URLGroupCrosswalk(unittest.TestCase):
    def test_distinguish_different_known_labels_from_missing(self):
        items=[row("a","https://one.invalid/a",version="v1",state="declared",evidence="a"*64),
               row("b","HTTPS://ONE.invalid:443/a",version="v2",state="restricted",evidence="b"*64),
               row("c","https://two.invalid/a",version=None,state="unknown",evidence=None),
               row("d","https://two.invalid/a",version="v1",state="declared",evidence="a"*64),
               row("e","https://three.invalid/a",version=None,state="missing",evidence=None),
               row("f","https://three.invalid/a",version=None,state="missing",evidence=None),
               row("g","https://four.invalid/a",version="v3",state="expired",evidence="c"*64)]
        report=r.report(items,"a"*40)
        self.assertEqual(report["normalized_url_group_crosswalk"],{
            "duplicate_groups":3,"different_known_version_labels":1,"different_known_evidence_labels":1,
            "different_license_state_labels":2,"groups_with_missing_version":2,"groups_with_missing_evidence":2,
            "mixed_present_missing_version":1,"mixed_present_missing_evidence":1})
        self.assertEqual(report,r.report(items[::-1],"a"*40));self.assertFalse(report["reuse_authorized"])
        self.assertNotIn("one.invalid",repr(report))
    def test_equal_labels_not_different_and_no_duplicates_explicit(self):
        a=row("a","https://one.invalid/a",evidence="a"*64)
        b=dict(a,id="b")
        for items in ([a],[a,b]):
            result=r.report(items,"b"*40)["normalized_url_group_crosswalk"]
            self.assertEqual(result["duplicate_groups"],len(items)-1)
            self.assertEqual(sum(v for k,v in result.items() if k!="duplicate_groups"),0)
    def test_delta_separately_discloses_before_after_group_state(self):
        a=row("a","https://one.invalid/a",version="v1",evidence="a"*64)
        b=dict(a,id="b",version="v2",evidence_sha256="b"*64)
        c=dict(b,version=None,evidence_sha256=None)
        v=r.compare([a,b],[a,c],"a"*40,"b"*40)
        self.assertEqual(v["before"]["normalized_url_group_crosswalk"]["different_known_version_labels"],1)
        self.assertEqual(v["after"]["normalized_url_group_crosswalk"]["different_known_version_labels"],0)
        self.assertEqual(v["after"]["normalized_url_group_crosswalk"]["mixed_present_missing_version"],1)
        self.assertFalse(v["fetch_authorized"])
if __name__=="__main__":unittest.main()
