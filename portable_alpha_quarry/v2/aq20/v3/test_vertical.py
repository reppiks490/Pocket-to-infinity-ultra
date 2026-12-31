import json,subprocess,sys,unittest,pathlib
HERE=pathlib.Path(__file__).resolve().parent
class AcceptanceTests(unittest.TestCase):
    def test_fixed_chain(self):
        cp=subprocess.run([sys.executable,"-B",str(HERE/"vertical_acceptance.py")],capture_output=True,check=True,timeout=60)
        r=json.loads(cp.stdout)
        self.assertEqual(r["status"],"verified_fixed_vertical")
        self.assertEqual(r["producer_calls"],11)
        self.assertEqual(r["selected_versions"],[3,5])
        self.assertEqual(r["dossier"]["before_observed_at"],"2026-01-04T00:00:00Z")
        self.assertIsNone(r["dossier"]["after_observed_at"])
        self.assertEqual(r["dossier"]["doi_change"],"changed")
        self.assertEqual(r["dossier"]["missing_reference_status"],"missing")
        self.assertEqual(r["manual"]["unrepaired_counts"],{"sections":3,"resolved":0,"broken":1})
        self.assertEqual(r["manual"]["repaired_counts"],{"sections":3,"resolved":1,"broken":0})
        self.assertEqual(r["negative_controls"]["duplicate_receipt_status"],"ambiguous")
        self.assertEqual(r["negative_controls"]["wrong_claim_digest_status"],"removed_identity_mismatch")
        self.assertEqual(r["negative_controls"]["tampered_receipt_reason"],"receipt_digest_mismatch")
        self.assertFalse(r["manual"]["active_redirect_created"])
if __name__=="__main__":unittest.main(verbosity=2)
