"""Explicit local/remote category counts must reconcile with declared executable total."""
import json,unittest
import test_doctor_crosscounts as fixture
class CategoryCoherence(unittest.TestCase):
    evidence=fixture.DoctorCrossCounts.evidence
    render=fixture.DoctorCrossCounts.render
    def test_explicit_category_contradictions_make_declared_split_unknown(self):
        for fields in ({"local":2,"remote":2},{"local":True,"remote":1},{"local":None,"remote":2},{"remote":3},{"local":"2"}):
            with self.subTest(fields=fields):
                x=self.evidence();x.update(fields)
                self.assertIn("Declared catalog: unknown",self.render(x))
                self.assertNotIn("4 records; 2 local/remote",self.render(x))
                self.assertEqual(json.loads(self.render(x,args=())),x)
    def test_consistent_legacy_absent_one_sided_and_both_category_shapes(self):
        for fields in ({},{"local":2},{"remote":2},{"local":1,"remote":1},{"local":0,"remote":2}):
            with self.subTest(fields=fields):
                x=self.evidence();x.update(fields)
                self.assertIn("Declared catalog: 4 records; 2 local/remote; 2 references",self.render(x))
    def test_zero_routes_explicit_zero_counts(self):
        x=self.evidence();x.update(executable=0,references=4,local=0,remote=0)
        self.assertIn("Declared catalog: 4 records; 0 local/remote; 4 references",self.render(x))
