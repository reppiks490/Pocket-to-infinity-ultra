"""Evidence-state association must not vanish during numeric membership churn."""
import unittest
from test_coverage_logical_membership import row,delta
class CoverageLogicalState(unittest.TestCase):
    def test_rekey_same_names_with_changed_state_is_visible(self):
        d=delta([row(1,"a"),row(2,"b")],[row(3,"a",state="blocked"),row(4,"b")])
        self.assertEqual(d["shared_groups_rekeyed_same_logical_membership"],1)
        self.assertEqual(d["shared_groups_logical_membership_changed"],0)
        self.assertEqual(d["shared_groups_logical_state_binding_changed"],1)
        self.assertFalse(d["receipt_authenticity_verified"])
    def test_state_signature_same_but_states_swapped_between_names(self):
        d=delta([row(1,"a"),row(2,"b",state="blocked")],[row(3,"a",state="blocked"),row(4,"b")])
        self.assertEqual(d["shared_groups_logical_state_binding_changed"],1)
        self.assertEqual(d["shared_groups_logical_membership_changed"],0)
    def test_no_change_after_rekey_and_duplicate_multiplicity(self):
        d=delta([row(1,"a"),row(2,"a",state="blocked")],[row(3,"a"),row(4,"a",state="blocked")])
        self.assertEqual(d["shared_groups_logical_state_binding_changed"],0)
        d=delta([row(1,"a"),row(2,"a",state="blocked")],[row(3,"a"),row(4,"a")])
        self.assertEqual(d["shared_groups_logical_state_binding_changed"],1)
