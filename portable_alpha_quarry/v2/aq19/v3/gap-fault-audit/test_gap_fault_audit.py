"""Fixed synthetic gap fault audit CLI tests; no live targets."""
import json,os,subprocess,sys,unittest
from pathlib import Path
CLI_COUNT=0
CHILD_COUNT=0
def invoke(args,env_override=None):
    global CLI_COUNT,CHILD_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-I","-B"]
    cmd+=(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("gap_fault_audit.py"))])
    env={"PATH":os.defpath,"LC_ALL":"C.UTF-8","TZ":"UTC"}
    if "AQ19C_CANDIDATE_SOURCE" in os.environ:env["AQ19C_CANDIDATE_SOURCE"]=os.environ["AQ19C_CANDIDATE_SOURCE"]
    if env_override is not None:env["AQ19C_CANDIDATE_SOURCE"]=env_override
    r=subprocess.run(cmd+args,env=env,text=True,capture_output=True,timeout=120)
    if r.stderr:raise AssertionError(r.stderr)
    o=json.loads(r.stdout);CHILD_COUNT+=o.get("actual_child_invocations") or 0
    return r.returncode,o
class FaultTests(unittest.TestCase):
    def test_small_matrix(self):
        rc,o=invoke(["--rows-per-part","2","--repeats","1"])
        self.assertEqual(rc,0);self.assertTrue(o["all_cases_passed"]);self.assertEqual(o["actual_child_invocations"],15)
        rows={r["case"]:r for r in o["runs"]}
        self.assertEqual(rows["complete_gain"]["gained"],[1,2]);self.assertTrue(rows["complete_gain"]["strict_verified"])
        self.assertEqual(rows["mixed_change"]["lost"],[1]);self.assertEqual(rows["mixed_change"]["gained"],[3])
        self.assertFalse(rows["duplicate_after"]["strict_verified"])
        self.assertTrue(rows["duplicate_repaired"]["strict_verified"])
        self.assertFalse(rows["extra_after"]["strict_verified"])
        self.assertEqual(rows["stale_manifest"]["exit"],2);self.assertIsNone(rows["stale_manifest"]["after_verified"])
        self.assertTrue(all(r["passed"] and r["peak_rss_kib"]>0 for r in rows.values()))
    def test_repeat_determinism(self):
        rc,o=invoke(["--rows-per-part","4","--repeats","2"])
        self.assertEqual(rc,0);self.assertEqual(o["actual_child_invocations"],30)
        self.assertTrue(o["all_cases_passed"])
        self.assertTrue(all(r["distinct_response_sha256"]==1 for r in o["case_summaries"]))
    def test_bound_refusals(self):
        for args in (["--rows-per-part","0"],["--rows-per-part","10001"],["--repeats","4"]):
            rc,o=invoke(args);self.assertEqual(rc,2);self.assertEqual(o["actual_child_invocations"],0)
    def test_fixed_pin_tamper(self):
        src=os.environ.get("AQ19C_CANDIDATE_SOURCE")
        if src is None:
            root=Path(__file__).with_name("candidate")
            src=json.dumps({n:(root/n).read_text() for n in ("gap_closure.py","pinned_recovery_preview.py","pinned_split_custody.py","pinned_csvqa.py")})
        d=json.loads(src);d["gap_closure.py"]+="\n"
        rc,o=invoke(["--rows-per-part","1","--repeats","1"],json.dumps(d))
        self.assertEqual(rc,2);self.assertEqual(o["actual_child_invocations"],0)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(FaultTests)
    o=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT,"ACTUAL_CHILD_INVOCATIONS",CHILD_COUNT)
    sys.exit(not o.wasSuccessful())
