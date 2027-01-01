"""Reference taxonomy is explicit evidence when provided, not inferred."""
import json,unittest
import test_doctor_crosscounts as fixture
class ReferenceTaxonomy(unittest.TestCase):
    evidence=fixture.DoctorCrossCounts.evidence
    render=fixture.DoctorCrossCounts.render
    def test_explicit_reference_labels_reconcile(self):
        for fields in ({"tool":1},{"tool":3},{"tool":True,"skill":1},{"tool":None},{"tool":"2"},{"tool":2,"skill":1}):
            with self.subTest(fields=fields):
                x=self.evidence();x.update(fields)
                self.assertIn("Declared catalog: unknown",self.render(x))
                self.assertEqual(json.loads(self.render(x,args=())),x)
    def test_exact_reference_labels_and_legacy(self):
        for fields in ({},{"local":2},{"tool":2},{"local":1,"remote":1,"tool":1,"skill":1},{"tool":2,"skill":0}):
            with self.subTest(fields=fields):
                x=self.evidence();x.update(fields)
                self.assertIn("Declared catalog: 4 records; 2 local/remote; 2 references",self.render(x))
    def test_empty_reference_taxonomy_does_not_invent_categories(self):
        x=self.evidence();x.update(executable=4,references=0,local=4,tool=0)
        self.assertIn("Declared catalog: 4 records; 4 local/remote; 0 references",self.render(x))
        x["tool"]=1
        self.assertIn("Declared catalog: unknown",self.render(x))
