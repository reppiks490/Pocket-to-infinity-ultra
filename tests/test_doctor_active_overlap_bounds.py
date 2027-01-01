"""Distinct unknown overlaps cannot be replaced by a precise readiness count."""
import itertools,unittest
import pocket
import test_doctor_crosscounts as f

class ActiveOverlapBounds(unittest.TestCase):
    evidence=f.DoctorCrossCounts.evidence
    render=f.DoctorCrossCounts.render
    def test_independent_exhaustive_three_set_oracle(self):
        checks=0
        for n in range(6):
            bounds={}
            for x,y,z in itertools.product(range(1<<n),repeat=3):
                key=(n,x.bit_count(),y.bit_count(),z.bit_count())
                size=(x&y&z).bit_count()
                lo,hi=bounds.get(key,(n,0))
                bounds[key]=(min(lo,size),max(hi,size))
                checks+=1
            for key,expected in bounds.items():
                self.assertEqual(pocket.active_overlap_bounds(*key),expected)
        self.assertEqual(checks,37449)
    def test_summary_bounds_and_legacy_unknown(self):
        r=self.evidence()
        registry=r["registry"]
        registry.update(rows=4,identity_matched_rows=3,identity_unmatched_or_ambiguous_rows=1,
                        metadata_invalid_rows=1,classes={"declared_active":3,"metadata_only":1})
        self.assertIn("Active matched metadata-valid rows: 1–3 (aggregate bounds only)",self.render(r))
        del registry["classes"]
        self.assertIn("Active matched metadata-valid rows: unknown",self.render(r))
    def test_bad_inputs_not_coerced(self):
        for args in ((4,5,3,2),(4,3,True,2),(4,3,2,-1),(2**63,0,0,0)):
            self.assertIsNone(pocket.active_overlap_bounds(*args))
