"""Fixed AQ19 recovery preview harness CLI tests."""
import json,os,sys,subprocess,unittest
from pathlib import Path
def invoke(*args):
    src=os.environ.get("AQ19B_AUDIT_SOURCE")
    cmd=[sys.executable,"-c",src] if src else [sys.executable,str(Path(__file__).with_name("recovery_fault_audit.py"))]
    r=subprocess.run(cmd+list(args),capture_output=True,timeout=90)
    return r.returncode,json.loads(r.stdout)
class Tests(unittest.TestCase):
    def test_all_fault_controls(self):
        rc,o=invoke("--rows-per-part","8","--repeats","1")
        self.assertEqual(rc,0,o);self.assertTrue(o["all_cases_passed"])
        self.assertEqual(o["schema"],"AQ19-V3-B-recovery-fault-audit")
        R={r["case"]:r for r in o["runs"]}
        self.assertEqual(o["actual_child_invocations"],17)
        self.assertEqual(R["valid_ordered"]["verified_parts"],3)
        self.assertEqual(R["reordered"]["verified_parts"],3)
        self.assertEqual(R["duplicate_expected"]["verified_parts"],2)
        self.assertEqual(R["duplicate_tampered"]["verified_parts"],2)
        self.assertEqual(R["missing_middle"]["verified_parts"],2)
        self.assertEqual(R["manifest_stale_pin"]["verified_parts"],None)
        self.assertEqual(R["late_malformed_frame"]["verified_parts"],None)
        self.assertEqual(R["truncated_tail"]["verified_parts"],2)
        self.assertEqual(R["raw_tamper"]["verified_parts"],2)
        self.assertEqual(R["logical_pin_mismatch"]["verified_parts"],2)
        self.assertEqual(R["header_mismatch"]["verified_parts"],2)
        self.assertEqual(R["late_utf8"]["verified_parts"],2)
        self.assertEqual(R["extra"]["verified_parts"],3)
        self.assertEqual(R["sequential_ordered"]["exit"],0)
        self.assertEqual(R["sequential_reordered"]["exit"],2)
        self.assertEqual(R["sequential_missing"]["exit"],2)
    def test_resource_and_subset_invariants(self):
        rc,o=invoke("--rows-per-part","11","--repeats","1")
        self.assertEqual(rc,0,o)
        for r in o["runs"]:
            self.assertTrue(r["passed"]);self.assertFalse(r["timed_out"])
            self.assertGreater(r["peak_rss_kib"],0);self.assertLessEqual(r["peak_rss_kib"],131072)
            self.assertGreater(r["elapsed_ms"],0)
            if r["mode"]=="preview":self.assertTrue(r["whole_null"])
        self.assertIn("not a universal",o["measurement_scope"])
    def test_bound_refusals(self):
        for args in [("--rows-per-part","0"),("--rows-per-part","100001"),("--repeats","0"),("--repeats","4")]:
            rc,o=invoke(*args);self.assertEqual(rc,2);self.assertEqual(o["actual_child_invocations"],0)
    def test_repeat_determinism(self):
        rc,o=invoke("--rows-per-part","3","--repeats","2");self.assertEqual(rc,0,o)
        self.assertEqual(o["actual_child_invocations"],34)
        self.assertTrue(all(r["distinct_response_sha256"]==1 for r in o["case_summaries"]))
if __name__=="__main__":unittest.main()
