"""Cross-state receipt label overlap should expose class combinations."""
import unittest
import coverage_matrix as m
from test_coverage_logical_membership import row
S="a"*40
class GroupSignatures(unittest.TestCase):
    def test_cross_state_signatures_distinguish_conflicting_classes(self):
        rows=[row(1,"a","1"*64),row(2,"b","1"*64,state="blocked"),
              row(3,"c","2"*64,state="reference"),row(4,"d","2"*64,state="missing_evidence"),
              row(5,"e","3"*64)]
        r=m.report(rows,S)
        self.assertEqual(r["receipt_group_state_signatures"],[
            {"states":["blocked","bound_declaration"],"groups":1},
            {"states":["bound_declaration"],"groups":1},
            {"states":["missing_evidence","reference"],"groups":1}])
        self.assertEqual(r["cross_state_receipt_groups"],2)
        self.assertFalse(r["promotion_authorized"])
    def test_same_group_duplicate_state_counted_once_and_unlabelled_excluded(self):
        rows=[row(1,"a","1"*64),row(2,"b","1"*64),row(3,"c",None)]
        r=m.report(rows,S)
        self.assertEqual(r["receipt_group_state_signatures"],[{"states":["bound_declaration"],"groups":1}])
        self.assertEqual(r["rows_without_receipt_group"],1)
    def test_empty_and_order_invariance(self):
        self.assertEqual(m.report([],S)["receipt_group_state_signatures"],[])
        rows=[row(1,"a","1"*64),row(2,"b","2"*64),row(3,"c","1"*64,state="blocked")]
        self.assertEqual(m.report(rows,S),m.report(list(reversed(rows)),S))
