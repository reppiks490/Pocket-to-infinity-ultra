"""Stable counts and labels alone cannot establish stable evidence membership."""
import unittest
import coverage_matrix as m

def row(i,name,group,state="synthetic_task_label"):
    return {"id":i,"kind":"local","name":name,"state":state,"receipt_group":group}
A="a"*64;B="b"*64;C="c"*64;D="d"*64
class GroupContinuity(unittest.TestCase):
    def test_constant_group_count_can_hide_reassignment(self):
        old=[row(1,"one",A),row(2,"two",B)]
        new=[row(1,"one",B),row(2,"two",A)]
        r=m.compare(old,new,"1"*40,"2"*40)
        self.assertEqual(r["before"]["distinct_receipt_groups"],r["after"]["distinct_receipt_groups"])
        g=r["receipt_group_delta"]
        self.assertEqual(g["shared_groups"],2)
        self.assertEqual(g["shared_groups_member_ids_changed"],2)
        self.assertEqual(g["stable_identity_group_changed_ids"],2)
        self.assertEqual(g["shared_groups_unchanged_binding"],0)
        self.assertIsNone(r["independent_execution_verified"])
    def test_membership_identity_and_state_distinct(self):
        old=[row(1,"one",A),row(2,"two",A),row(3,"three",B),row(4,"four",C)]
        new=[row(1,"changed",A),row(2,"two",A,"startup_label"),row(3,"three",B),row(5,"five",D)]
        g=m.compare(old,new,"1"*40,"2"*40)["receipt_group_delta"]
        self.assertEqual(g["shared_groups"],2)
        self.assertEqual(g["introduced_groups"],1);self.assertEqual(g["removed_groups"],1)
        self.assertEqual(g["shared_groups_member_ids_changed"],0)
        self.assertEqual(g["shared_groups_identity_binding_changed"],1)
        self.assertEqual(g["shared_groups_state_binding_changed"],1)
        self.assertEqual(g["shared_groups_unchanged_binding"],1)
    def test_order_invariance_and_group_presence_transition(self):
        old=[row(1,"one",A),row(2,"two",None),row(3,"three",B)]
        new=[row(1,"one",None),row(2,"two",A),row(3,"three",B)]
        r=m.compare(old,new,"1"*40,"2"*40)
        self.assertEqual(r,m.compare(old[::-1],new[::-1],"1"*40,"2"*40))
        g=r["receipt_group_delta"]
        self.assertEqual(g["stable_identity_group_gained_ids"],1)
        self.assertEqual(g["stable_identity_group_lost_ids"],1)
        self.assertEqual(g["stable_identity_group_changed_ids"],0)
        self.assertEqual(g["shared_groups_unchanged_binding"],1)
        self.assertFalse(r["promotion_authorized"])
