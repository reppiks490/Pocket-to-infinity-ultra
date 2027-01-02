"""Identical returns across absent/unobserved stages are not continuity."""
import unittest
import registry_route_metadata as m
class SameMetadataGap(unittest.TestCase):
    def test_same_route_values_after_unknown_stage_are_observations_only(self):
        row={1:(b"a"*32,)*4}
        r=m.compare_metadata([("OBSERVED",row),("READ_REFUSED",None),("OBSERVED",row)])
        x=r["nonadjacent_metadata"]
        self.assertEqual(x["same_value_reobserved_ids"],1)
        self.assertEqual(x["same_value_reobservations"],1)
        self.assertEqual(x["after_verified_absence_same_value_ids"],0)
        self.assertEqual(x["across_unverified_same_value_ids"],1)
        self.assertFalse(x["intervening_values_inferred"])
        self.assertEqual(r["status"],"UNVERIFIED")
        self.assertEqual(r["nonadjacent_route_membership"]["unchanged_observations"],1)
    def test_same_reference_values_after_verified_absence_and_unknown(self):
        row={1:(b"a"*32,)*2}
        r=m.compare_reference_metadata([("OBSERVED",row),("OBSERVED",{}),("READ_REFUSED",None),("OBSERVED",row)])
        x=r["nonadjacent_metadata"]
        self.assertEqual(x["same_value_reobserved_ids"],1)
        self.assertEqual(x["after_verified_absence_same_value_ids"],1)
        self.assertEqual(x["across_unverified_same_value_ids"],1)
        self.assertEqual(x["changed_distinct_ids"],0)
        self.assertEqual(r["status"],"REVIEW")
    def test_reference_membership_exact_reobservation_and_adjacent_control(self):
        r=m.compare_reference_membership([("OBSERVED",{1}),("READ_REFUSED",None),("OBSERVED",{1}),("OBSERVED",{1})])
        self.assertEqual(r["unchanged_nonadjacent_observations"],1)
        self.assertEqual(r["changed_nonadjacent_observations"],0)
        self.assertEqual(r["status"],"UNVERIFIED")
        self.assertFalse(r["intervening_membership_inferred"])
        row={1:(b"a"*32,)*4}
        x=m.compare_metadata([("OBSERVED",row),("OBSERVED",row)])
        self.assertEqual(x["nonadjacent_metadata"]["same_value_reobserved_ids"],0)
