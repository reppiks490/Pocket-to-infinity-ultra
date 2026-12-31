import json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
class TestFixedDataVertical(unittest.TestCase):
    def test_fixed_verified_subset_chart_hierarchy(self):
        p=subprocess.run([sys.executable,"-B",str(HERE/"vertical_data_acceptance.py")],capture_output=True,check=True,timeout=60)
        r=json.loads(p.stdout);self.assertEqual(r["status"],"verified_fixed_data_vertical")
        self.assertEqual(r["producer_calls"],12)
        self.assertEqual(r["complete"]["fine_usable"],300)
        self.assertEqual(r["complete"]["effective"],["100","128","90","108",750])
        self.assertEqual(r["incomplete"]["valid_ordinals"],[1,5,6])
        self.assertEqual(r["incomplete"]["missing"],[2])
        self.assertEqual(r["incomplete"]["quarantined"],[3,4])
        self.assertEqual(r["incomplete"]["extras"],[9])
        self.assertEqual(r["incomplete"]["fine_usable"],75);self.assertFalse(r["incomplete"]["finest_supported"])
        self.assertEqual(r["no_middle"]["status"],"direct_only")
        self.assertIsNone(r["no_middle"]["computed"])
        self.assertEqual(r["quality"]["excluded_ordinals"],[2])
        self.assertEqual(r["quality"]["fine_usable"],225)
        self.assertEqual(r["partial_conflict"]["status"],"blocked_conflict")
        self.assertIsNone(r["partial_conflict"]["effective"])
        self.assertEqual(r["partial_conflict"]["first_conflict"]["reason"],"partial_direct_bound_mismatch")
        self.assertEqual(r["negative_controls"]["manifest_pin"],"manifest_pin_mismatch")
        self.assertEqual(r["negative_controls"]["old_sequential"],"unexpected_ordinal")
if __name__=="__main__":unittest.main(verbosity=2)
