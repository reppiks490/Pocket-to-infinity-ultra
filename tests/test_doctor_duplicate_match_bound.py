"""Duplicate surplus proves at least one numeric ID is not uniquely matchable."""
import unittest
import test_doctor_crosscounts as fixture
class DuplicateMatchBound(unittest.TestCase):
    evidence=fixture.DoctorCrossCounts.evidence
    render=fixture.DoctorCrossCounts.render
    def test_nonzero_duplicate_surplus_cannot_match_every_distinct_id(self):
        for distinct,surplus in ((3,1),(2,2),(1,3)):
            with self.subTest(distinct=distinct,surplus=surplus):
                x=self.evidence();r=x["registry"]
                r.update(record_distinct_valid_ids=distinct,record_duplicate_surplus_rows=surplus,
                         identity_matched_rows=distinct,identity_unmatched_or_ambiguous_rows=4-distinct,
                         distinct_valid_smoke_paths=distinct)
                view=self.render(x)
                self.assertIn("Record IDs: "+str(distinct)+" distinct valid",view)
                self.assertIn("Registry identity: unknown",view)
                self.assertIn("Matched smoke paths: unknown",view)
    def test_feasible_upper_bound_and_zero_surplus_remain_displayable(self):
        x=self.evidence();r=x["registry"]
        r.update(record_distinct_valid_ids=3,record_duplicate_surplus_rows=1,identity_matched_rows=2,
                 identity_unmatched_or_ambiguous_rows=2,distinct_valid_smoke_paths=2)
        self.assertIn("Registry identity: 2 matched",self.render(x))
        self.assertIn("Matched smoke paths: 2",self.render(x))
        self.assertIn("Registry identity: 4 matched",self.render(self.evidence()))
