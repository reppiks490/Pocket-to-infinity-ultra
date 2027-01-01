"""Same binding observed again is not continuity across nonunique stages."""
import unittest
import test_registry_identity_crosswalk as fixtures
import registry_version_audit as m

class IdentityGapReturn(unittest.TestCase):
    setUp=fixtures.IdentityCrosswalk.setUp
    stage=fixtures.IdentityCrosswalk.stage
    def test_same_numeric_id_after_absence_and_ambiguity(self):
        a=self.stage([(1,"local","a"),(2,"local","b")])
        b=self.stage([(2,"local","b"),(3,"local","b")])
        c=self.stage([(1,"local","a"),(2,"local","b")])
        x=m.compare_history([a,b,c])["identity_crosswalk"]
        self.assertEqual(x["gap_same_id_unique_identities"],2)
        self.assertEqual(x["gap_after_absence_same_id_identities"],1)
        self.assertEqual(x["gap_after_ambiguity_same_id_identities"],1)
        self.assertEqual(x["gap_changed_unique_identities"],0)
        self.assertFalse(x["intervening_bindings_inferred"])
    def test_mixed_gap_class_and_repeat_count(self):
        a=self.stage([(1,"local","a")]); b=self.stage([])
        c=self.stage([(1,"local","a"),(2,"local","a")]); d=self.stage([(1,"local","a")])
        e=self.stage([]); f=self.stage([(1,"local","a")])
        x=m.compare_history([a,b,c,d,e,f])["identity_crosswalk"]
        self.assertEqual(x["gap_same_id_unique_identities"],1)
        self.assertEqual(x["gap_same_id_observations"],2)
        self.assertEqual(x["gap_after_absence_same_id_identities"],1)
        self.assertEqual(x["gap_after_ambiguity_same_id_identities"],1)
    def test_adjacent_unchanged_not_a_gap(self):
        a=self.stage([(1,"local","a")]); b=self.stage([(1,"local","a")])
        r=m.compare_history([a,b]); x=r["identity_crosswalk"]
        self.assertEqual(x["gap_same_id_unique_identities"],0)
        self.assertEqual(r["status"],"OBSERVED_BINDINGS_CONTINUOUS")
