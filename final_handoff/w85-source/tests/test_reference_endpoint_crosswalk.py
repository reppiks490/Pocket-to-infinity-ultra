"""Stable unique URL labels across snapshots are distinct from ID continuity."""
import unittest
import reference_provenance as r
from test_reference_provenance import row

class EndpointCrosswalk(unittest.TestCase):
    def test_unique_url_shift_not_confused_with_added_removed_id(self):
        a=[row("a","HTTPS://ONE.invalid:443/a/%7e",version="v1",evidence="a"*64),
           row("same","https://two.invalid/a",version="v1"),
           row("gone","https://three.invalid/a")]
        b=[row("moved","https://one.invalid/a/~",family="new",version="v2",state="restricted",evidence="b"*64),
           row("same","https://two.invalid/a",version="v1"),
           row("new","https://four.invalid/a")]
        out=r.compare(a,b,"a"*40,"b"*40)
        x=out["normalized_url_endpoint_crosswalk"]
        self.assertEqual(x,{"retained_urls":2,"introduced_urls":1,"removed_urls":1,"retained_unique_both":2,
          "retained_ambiguous_either":0,"unique_same_id":1,"unique_id_changed":1,"unique_family_label_changed":1,
          "unique_version_label_changed":1,"unique_license_state_label_changed":1,"unique_evidence_label_changed":1,
          "identity_verified":False})
        self.assertEqual(out["delta"]["added_ids"],2);self.assertEqual(out["delta"]["removed_ids"],2)
        self.assertNotIn("one.invalid",repr(out));self.assertFalse(out["reuse_authorized"])
    def test_ambiguous_url_never_supplies_unique_match(self):
        a=[row("a","https://one.invalid/a"),row("b","https://one.invalid/a")]
        b=[row("a","https://one.invalid/a")]
        for left,right in ((a,b),(b,a)):
            x=r.compare(left,right,"a"*40,"b"*40)["normalized_url_endpoint_crosswalk"]
            self.assertEqual(x["retained_urls"],1)
            self.assertEqual(x["retained_ambiguous_either"],1)
            self.assertEqual(x["retained_unique_both"],0);self.assertEqual(x["unique_same_id"],0)
    def test_order_and_empty_scope(self):
        a=[row("a","https://one.invalid/a"),row("b","https://two.invalid/a")]
        self.assertEqual(r.compare(a,a[::-1],"a"*40,"b"*40),r.compare(a[::-1],a,"a"*40,"b"*40))
        x=r.compare([],a,"a"*40,"b"*40)["normalized_url_endpoint_crosswalk"]
        self.assertEqual(x["introduced_urls"],2);self.assertEqual(x["retained_urls"],0)
        self.assertFalse(x["identity_verified"])
if __name__=="__main__":unittest.main()
