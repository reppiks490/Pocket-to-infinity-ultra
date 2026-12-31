"""Strict synthetic parser for known offline verifier log format."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import verify_review_logs as v

HEADER="test_first (example.Fixture.test_first) ... "
SECOND="test_second (example.Fixture.test_second) ... ok"
TAIL="\n----------------------------------------------------------------------\nRan 2 tests in 0.100s\n\nOK\ncalculus 3 examples, independent checks, null, unknown-field and negative cases PASS\nVerified 4 offline executions and 4 negative controls against the ledger.\n"
NORMAL=(HEADER+"ok\n"+SECOND+"\n"+TAIL).encode()
WARN=(HEADER+"/fixture.py:1: ResourceWarning: unclosed database in <synthetic>\n  fixture()\nResourceWarning: Enable tracemalloc to get the object allocation traceback\nok\n"+SECOND+"\n"+TAIL).encode()
def parse(b):return v.parse(b,expected_tests=2,expected_packs={"calculus":3},expected_pairs=4)

class ReviewLogs(unittest.TestCase):
    def test_wall_time_not_result_identity(self):
        a=parse(NORMAL);b=parse(NORMAL.replace(b"0.100s",b"0.900s"))
        self.assertEqual(a["test_result_sha256"],b["test_result_sha256"])
        self.assertNotEqual(a["log_sha256"],b["log_sha256"])
        self.assertEqual(a["status"],"PASSED_CLEAN")
    def test_warning_not_laundered_and_test_identity_preserved(self):
        a=parse(NORMAL);b=parse(WARN)
        self.assertEqual(a["test_result_sha256"],b["test_result_sha256"])
        self.assertEqual(b["status"],"PASSED_WITH_RESOURCE_WARNINGS")
        self.assertEqual(b["unclosed_database_warnings"],1)
        self.assertFalse(b["execution_authorized"])
    def test_duplicate_or_missing_test_refused(self):
        for raw in (NORMAL.replace(SECOND.encode(),(HEADER+"ok").encode()),
                    NORMAL.replace((SECOND+"\n").encode(),b"")):
            with self.assertRaises(ValueError):parse(raw)
    def test_skip_failure_and_truncation_refuse(self):
        for raw in (NORMAL.replace(b"... ok",b"... skipped 'fixture'",1),
                    NORMAL.replace(b"... ok",b"... FAIL",1),NORMAL.split(b"Verified ")[0]):
            with self.assertRaises(ValueError):parse(raw)
    def test_pack_count_and_ledger_mismatch_refuse(self):
        for raw in (NORMAL.replace(b"calculus 3",b"calculus 2"),NORMAL.replace(b"4 negative controls",b"3 negative controls")):
            with self.assertRaises(ValueError):parse(raw)
    def test_unclaimed_standalone_ok_and_unknown_output_refused(self):
        for raw in (b"ok\n"+NORMAL,NORMAL.replace(b"\nOK\n",b"\nUNKNOWN\nOK\n")):
            with self.assertRaises(ValueError):parse(raw)

    def test_nonphysical_line_separators_refuse(self):
        for separator in ("\u2028","\u2029","\u0085","\v","\f","\r"):
            with self.subTest(separator=repr(separator)):
                raw=NORMAL.decode().replace("\n",separator).encode()
                with self.assertRaises(ValueError):parse(raw)
        self.assertEqual(parse(NORMAL.replace(b"\n",b"\r\n"))["status"],"PASSED_CLEAN")

    def test_fake_warning_substring_cannot_launder_failure(self):
        for bad in (b"FAIL ResourceWarning: unclosed database",
                    b"ERROR: ResourceWarning: unclosed database",
                    b"ResourceWarning: unclosed database text without location"):
            raw=WARN.replace(b"/fixture.py:1: ResourceWarning: unclosed database in <synthetic>",bad)
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):parse(raw)

    def test_excess_warning_continuation_is_not_silently_ignored(self):
        raw=WARN.replace(b"  fixture()\n",b"  fixture()\n  FAIL unclaimed test output\n")
        with self.assertRaises(ValueError):parse(raw)

    def test_two_real_warning_frames_remain_scoped(self):
        raw=WARN.replace(b"ok\n"+SECOND.encode(),b"/other.py:2: ResourceWarning: unclosed database in <synthetic>\n  other()\nok\n"+SECOND.encode(),1)
        result=parse(raw)
        self.assertEqual(result["status"],"PASSED_WITH_RESOURCE_WARNINGS")
        self.assertEqual(result["unclosed_database_warnings"],2)
