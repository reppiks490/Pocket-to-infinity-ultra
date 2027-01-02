"""Explicit classification and dispatch receipts must support inspection-only claims."""
import json,unittest
import test_doctor_crosscounts as fixture
class InspectionScope(unittest.TestCase):
    evidence=fixture.DoctorCrossCounts.evidence
    render=fixture.DoctorCrossCounts.render
    def test_unknown_class_and_malformed_dispatch_refuse_smoke_claim(self):
        for fields in ({'classes':{'declared_active':3,'unknown_future':1}},{'classes':{'declared_active':3,'\n':1}},{'dispatched':1},{'dispatched':False},{'dispatched':None},{'dispatched':'0'},{'dispatched':-1}):
            with self.subTest(fields=fields):
                x=self.evidence();x['registry'].update(fields)
                self.assertIn('Matched smoke paths: unknown',self.render(x))
                self.assertEqual(json.loads(self.render(x,args=())),x)
    def test_current_exact_class_and_zero_dispatch_legacy_absence(self):
        for fields in ({},{'classes':{'declared_active':3,'metadata_only':1},'dispatched':0},{'classes':{'declared_active':3,'other_or_unknown':1}}):
            x=self.evidence();x['registry'].update(fields)
            self.assertIn('Matched smoke paths: 3 (inspection only)',self.render(x))
