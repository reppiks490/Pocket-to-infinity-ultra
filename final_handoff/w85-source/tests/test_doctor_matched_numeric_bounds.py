"""Aggregate structural match and numeric grammar counts yield only a range."""
import itertools,json,unittest
import pocket
import test_doctor_crosscounts as f
class MatchedNumericBounds(unittest.TestCase):
    evidence=f.DoctorCrossCounts.evidence
    render=f.DoctorCrossCounts.render
    def test_independent_exhaustive_set_overlap_oracle(self):
        checks=0
        for d in range(9):
            for a in range(d+1):
                above=set(range(a))
                for m in range(d+1):
                    actual=[len(set(s)-above)for s in itertools.combinations(range(d),m)]
                    self.assertEqual(pocket.matched_numeric_bounds(d,a,m),(min(actual),max(actual)));checks+=len(actual)
        self.assertEqual(checks,4097)
    def receipt(self,above,matched):
        x=self.evidence();r=x['registry'];r.update(record_ids_above_numeric_lookup=above,numeric_lookup_max_ascii_digits=18,identity_matched_rows=matched,identity_unmatched_or_ambiguous_rows=4-matched,distinct_valid_smoke_paths=min(matched,3));return x
    def test_range_and_exact_cases_not_execution_claim(self):
        for above,matched,want in ((2,3,'1–2'),(0,3,'3–3'),(4,3,'0–0'),(2,0,'0–0')):
            x=self.receipt(above,matched);self.assertIn(f'Matched IDs within numeric grammar: {want} (aggregate bounds only)',self.render(x));self.assertEqual(json.loads(self.render(x,args=())),x)
    def test_out_of_domain_or_missing_inputs_unknown(self):
        for x in (self.evidence(),self.receipt(5,3),self.receipt(2,5)):
            self.assertIn('Matched IDs within numeric grammar: unknown',self.render(x))
        for args in ((4,5,1),(True,0,0),(2,1,3),(2**63,1,1)):
            self.assertIsNone(pocket.matched_numeric_bounds(*args))
