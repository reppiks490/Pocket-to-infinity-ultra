"""Typed synthetic result receipts; zero real route executions or approvals."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import receipt_compare as cmp

BASE={"scope":"synthetic_fixture","source_head":"a"*40,"source_sha256":"b"*64,
      "generation":1,"route_sha256":"c"*64,"arguments_sha256":"d"*64,"schema_sha256":"e"*64,
      "platform":"linux","runtime":"python-3.12.16","status":"PASSED","count":3,
      "result_sha256":"f"*64,"artifact_sha256":"1"*64,"refusal_code":None,
      "run_id":"1"*32,"receipt_group":"2"*64}

def row(**kwargs):return dict(BASE,**kwargs)
class ReceiptCompare(unittest.TestCase):
    def check(self,rows,mode="exact",baseline=BASE):
        r=cmp.compare(baseline,rows,artifact_mode=mode)
        self.assertFalse(r["execution_authorized"])
        self.assertFalse(r["invocation_authorized"])
        self.assertIsNone(r["independent_executions_verified"])
        return r
    def one(self,changes,mode="exact",baseline=BASE):
        return self.check([dict(baseline,run_id="3"*32,receipt_group="4"*64,**changes)],mode,baseline)["comparisons"][0]
    def test_exact_valid_receipt_shape(self):
        r=self.check([row(run_id="3"*32,receipt_group="4"*64)])
        self.assertEqual(r["comparisons"][0]["status"],"EXACT_MATCH")
        self.assertEqual(r["matching_distinct_group_labels"],1)
    def test_hash_swaps_generation_route_and_args_pin_mismatch(self):
        for field,value in [("source_head","9"*40),("source_sha256","9"*64),("generation",2),
                            ("route_sha256","9"*64),("arguments_sha256","9"*64),("schema_sha256","9"*64)]:
            with self.subTest(field=field):self.assertEqual(self.one({field:value})["reason"],"BINDING_MISMATCH")
    def test_fractional_bool_and_missing_fields_refused(self):
        for count in (3.0,True,-1):
            self.assertEqual(self.one({"count":count})["reason"],"INVALID_RECEIPT")
        bad=row(run_id="3"*32,receipt_group="4"*64);del bad["artifact_sha256"]
        self.assertEqual(self.check([bad])["comparisons"][0]["reason"],"INVALID_RECEIPT")
    def test_output_and_count_must_match(self):
        self.assertEqual(self.one({"result_sha256":"9"*64})["reason"],"RESULT_MISMATCH")
        self.assertEqual(self.one({"count":4})["reason"],"RESULT_MISMATCH")
    def test_legitimate_artifact_variability_not_exact_or_missing(self):
        self.assertEqual(self.one({"artifact_sha256":"9"*64})["reason"],"ARTIFACT_MISMATCH")
        self.assertEqual(self.one({"artifact_sha256":"9"*64},"semantic")["status"],"SEMANTIC_MATCH_ARTIFACT_VARIES")
        self.assertEqual(self.one({"artifact_sha256":None},"semantic")["reason"],"INVALID_RECEIPT")
    def test_none_artifact_mode_is_explicit(self):
        baseline=row(artifact_sha256=None)
        self.assertEqual(self.one({},mode="none",baseline=baseline)["status"],"EXACT_MATCH")
        self.assertEqual(self.one({"artifact_sha256":"1"*64},mode="none",baseline=baseline)["reason"],"ARTIFACT_MISMATCH")
    def test_refusal_has_distinct_shape(self):
        baseline=row(status="REFUSED",count=1,result_sha256=None,artifact_sha256=None,refusal_code="INPUT_INVALID")
        self.assertEqual(self.one({},mode="none",baseline=baseline)["status"],"EXACT_MATCH")
        self.assertEqual(self.one({"refusal_code":"TIMEOUT"},mode="none",baseline=baseline)["reason"],"RESULT_MISMATCH")
        self.assertEqual(self.one({"result_sha256":"f"*64},mode="none",baseline=baseline)["reason"],"INVALID_RECEIPT")
    def test_duplicate_run_or_group_cannot_inflate_count(self):
        r=self.check([row(run_id="3"*32,receipt_group="4"*64),row(run_id="3"*32,receipt_group="5"*64),
                      row(run_id="6"*32,receipt_group="4"*64),row(run_id="7"*32,receipt_group=BASE["receipt_group"])])
        self.assertEqual([x["reason"] for x in r["comparisons"]],["CONFLICTING_RUN_LABEL","CONFLICTING_RUN_LABEL",None,"REPEATED_GROUP_LABEL"])
        self.assertEqual(r["matching_distinct_group_labels"],1)
    def test_platform_and_runtime_scopes_not_mixed(self):
        self.assertEqual(self.one({"platform":"windows"})["reason"],"PLATFORM_MISMATCH")
        self.assertEqual(self.one({"runtime":"python-3.13.0"})["reason"],"PLATFORM_MISMATCH")
    def test_invalid_baseline_and_mode_refused(self):
        for baseline,mode in [(row(count=3.0),"exact"),(BASE,"auto"),(row(artifact_sha256=None),"exact")]:
            with self.assertRaises(ValueError):self.check([],mode,baseline)
