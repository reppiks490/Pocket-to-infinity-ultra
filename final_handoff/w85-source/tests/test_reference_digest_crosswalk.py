"""Supplied evidence labels can bridge different URL labels without proving identity."""
import unittest
import reference_provenance as m
def row(i,path,evidence=None,family="fixture",license="unknown"):
    return dict(id=i,url="https://demo.invalid/"+path,family=family,version=None,license_state=license,evidence_sha256=evidence)
A="a"*64;B="b"*64
class DigestCrosswalk(unittest.TestCase):
    def test_shared_digest_label_across_endpoints_not_duplicate_evidence(self):
        rows=[row("a","one",A),row("b","two",A,"other","restricted"),row("c","one",None)]
        r=m.report(rows,"1"*40);x=r["evidence_label_crosswalk"]
        self.assertEqual(x["known_distinct_labels"],1)
        self.assertEqual(x["multi_endpoint_labels"],1)
        self.assertEqual(x["cross_family_labels"],1)
        self.assertEqual(x["mixed_license_state_labels"],1)
        self.assertEqual(x["rows_missing_evidence_label"],1)
        self.assertFalse(x["content_identity_verified"])
    def test_unique_label_url_and_id_migration_distinct(self):
        a=[row("a","old",A),row("b","same",B)];b=[row("new","new",A),row("b","same",B)]
        x=m.compare(a,b,"1"*40,"2"*40)["evidence_label_delta"]
        self.assertEqual(x["retained_labels"],2)
        self.assertEqual(x["unique_both_labels"],2)
        self.assertEqual(x["unique_endpoint_changed_labels"],1)
        self.assertEqual(x["unique_storage_id_changed_labels"],1)
        self.assertFalse(x["content_identity_verified"])
    def test_ambiguous_label_groups_do_not_certify_migration(self):
        a=[row("a","one",A),row("b","two",A),row("c","missing",None)]
        b=[row("d","three",A),row("e","missing2",None)]
        x=m.compare(a,b,"1"*40,"2"*40)["evidence_label_delta"]
        self.assertEqual(x["retained_ambiguous_either"],1)
        self.assertEqual(x["unique_endpoint_changed_labels"],0)
        self.assertEqual(x["retained_labels"],1)
        self.assertFalse(m.compare(a,b,"1"*40,"2"*40)["reuse_authorized"])
