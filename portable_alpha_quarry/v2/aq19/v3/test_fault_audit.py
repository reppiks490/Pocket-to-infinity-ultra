"""Actual subprocess evidence controls for the fixed local AQ03 fault audit."""
import hashlib,json,pathlib,shutil,subprocess,sys,tempfile,unittest
P=pathlib.Path(__file__).with_name("fault_audit.py")
def run(*args):
    r=subprocess.run([sys.executable,"-I","-B",str(P),*args],capture_output=True,timeout=90)
    return r.returncode,json.loads(r.stdout)
class Tests(unittest.TestCase):
    def test_small_fixed_suite(self):
        c,o=run("--rows-per-part","16","--repeats","1");self.assertEqual(c,0,o)
        self.assertTrue(o["all_cases_passed"])
        self.assertEqual(o["case_count"],10)
        self.assertEqual(o["actual_child_invocations"],10)
        self.assertEqual(o["completed_valid_controls"],1)
        self.assertEqual(o["fail_closed_controls"],9)
        results={x["case"]:x for x in o["runs"]}
        expected={"valid":"ok","truncated_tail":"truncated_part","tampered_tail":"raw_digest_mismatch",
          "late_utf8":"logical_incomplete","late_record_limit":"logical_incomplete","oversize_part":"manifest_invalid",
          "oversize_total":"manifest_invalid","missing_tail":"missing_part","reordered_tail":"unexpected_ordinal","trailing":"trailing_bytes"}
        self.assertEqual({k:v["expected_reason"] for k,v in results.items()},expected)
        self.assertEqual(results["valid"]["joined"]["rows"],48)
        self.assertEqual(results["valid"]["joined"]["numeric_cells"],48)
        self.assertEqual(results["valid"]["accepted_parts"],3)
        for k,v in results.items():
            self.assertTrue(v["passed"]);self.assertFalse(v["timed_out"])
            self.assertGreater(v["peak_rss_kib"],0);self.assertGreater(v["elapsed_ms"],0)
            if k!="valid":self.assertIsNone(v["joined"])
        self.assertEqual(results["truncated_tail"]["accepted_parts"],2)
        self.assertEqual(results["tampered_tail"]["accepted_parts"],2)
        self.assertEqual(results["late_utf8"]["accepted_parts"],2)
        self.assertEqual(results["late_record_limit"]["accepted_parts"],2)
        self.assertEqual(results["trailing"]["accepted_parts"],3)
    def test_deterministic_repetition(self):
        c,o=run("--rows-per-part","4","--repeats","2");self.assertEqual(c,0,o)
        self.assertEqual(o["actual_child_invocations"],20)
        for x in o["case_summaries"]:
            self.assertEqual(x["samples"],2);self.assertEqual(x["distinct_response_sha256"],1)
            self.assertGreater(x["median_ms"],0);self.assertGreater(x["max_peak_rss_kib"],0)
    def test_source_pin_refusal_before_launch(self):
        with tempfile.TemporaryDirectory() as td:
            dest=pathlib.Path(td);shutil.copy2(P,dest/P.name)
            shutil.copytree(P.parent/"candidate",dest/"candidate")
            q=dest/"candidate"/"split_custody.py"
            q.write_bytes(q.read_bytes()+b"\n# synthetic pin mismatch\n")
            r=subprocess.run([sys.executable,"-I","-B",str(dest/P.name),"--rows-per-part","4","--repeats","1"],capture_output=True,timeout=30)
            o=json.loads(r.stdout);self.assertEqual(r.returncode,2,o);self.assertEqual(o["actual_child_invocations"],0)
            self.assertEqual(o["error"],"candidate_source_pin")
    def test_bounds_before_child(self):
        for flags in [("--rows-per-part","0"),("--rows-per-part","100001"),("--repeats","0"),("--repeats","4")]:
            c,o=run(*flags);self.assertEqual(c,2,o);self.assertEqual(o["actual_child_invocations"],0)
if __name__=="__main__":unittest.main()
