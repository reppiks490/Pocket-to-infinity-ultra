"""Aggregate-only claims use a portable count range, not raw-row budget."""
import unittest
import coverage_matrix as m

class AggregateDenominator(unittest.TestCase):
    def test_aggregate_claim_can_exceed_raw_row_cap(self):
        for total in (16401,1000000,2**53-1):
            r=m.owner_claim_matrix(total,{"reference":total-1,"missing_evidence":1},{"reference":1},"a"*40)
            self.assertEqual(r["rows"],total)
            self.assertEqual(sum(s["rows"] for s in r["states"].values()),total)
            self.assertIsNone(r["distinct_ids"])
            self.assertIsNone(r["independent_execution_verified"])
            self.assertFalse(r["promotion_authorized"])
    def test_range_and_reconciliation_controls(self):
        for total,classes in ((2**53,{"reference":2**53}),(16401,{"reference":16400}),(16401,{"reference":True}), (True,{"reference":1})):
            with self.subTest(total=total),self.assertRaises(ValueError):
                m.owner_claim_matrix(total,classes,{},"a"*40)
    def test_raw_row_budget_unchanged(self):
        with self.assertRaises(ValueError):m.report([{}]*(m.MAX_ROWS+1),"a"*40)
if __name__=="__main__":unittest.main()
