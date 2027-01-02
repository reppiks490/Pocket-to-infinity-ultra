"""Group membership must distinguish storage ID churn from logical identity."""
import unittest
import coverage_matrix as m
A="a"*40; B="b"*40; G="1"*64
def row(i,name,group=G,state="bound_declaration"):
    return dict(id=i,name=name,kind="local",state=state,receipt_group=group)
def delta(old,new):return m.compare(old,new,A,B)["receipt_group_delta"]
class CoverageLogicalMembership(unittest.TestCase):
    def test_rekey_same_logical_membership(self):
        d=delta([row(1,"a"),row(2,"b")],[row(3,"a"),row(4,"b")])
        self.assertEqual(d["shared_groups_member_ids_changed"],1)
        self.assertEqual(d["shared_groups_logical_membership_changed"],0)
        self.assertEqual(d["shared_groups_rekeyed_same_logical_membership"],1)
        self.assertFalse(d["receipt_authenticity_verified"])
    def test_duplicate_logical_multiplicity_not_collapsed(self):
        d=delta([row(1,"a"),row(2,"a")],[row(3,"a"),row(4,"b")])
        self.assertEqual(d["shared_groups_logical_membership_changed"],1)
        self.assertEqual(d["shared_groups_rekeyed_same_logical_membership"],0)
    def test_same_ids_identity_change_and_state_only(self):
        d=delta([row(1,"a"),row(2,"b")],[row(1,"a"),row(2,"c")])
        self.assertEqual(d["shared_groups_member_ids_changed"],0)
        self.assertEqual(d["shared_groups_logical_membership_changed"],1)
        d=delta([row(1,"a")],[row(1,"a",state="blocked")])
        self.assertEqual(d["shared_groups_logical_membership_changed"],0)
        self.assertEqual(d["shared_groups_state_binding_changed"],1)
