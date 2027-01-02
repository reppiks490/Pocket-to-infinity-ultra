"""Synthetic cross-module discovery -> evidence -> plan-only composition."""
import pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import intent_retrieval as intent
import coverage_matrix as coverage
import route_policy_proof as policy
import review_workflow as workflow

SOURCE="a"*40
SCHEMA={"count":{"kind":"integer","required":True,"nullable":False}}
RAW='{"count":1}'

def fixture():
    ds=[{"id":1,"name":"fixture.table_summary","aliases":["summarize table"],
         "description":"synthetic table summary","state":"declared"},
        {"id":2,"name":"fixture.other","aliases":["other"],
         "description":"different task","state":"declared"}]
    rows=[{"id":1,"kind":"local","name":"fixture.table_summary","state":"bound_declaration","receipt_group":None},
          {"id":2,"kind":"local","name":"fixture.other","state":"bound_declaration","receipt_group":None}]
    coverage_hash=coverage.report(rows,SOURCE)["source_bound_sha256"]
    pins={"descriptor_sha256":intent.prepare(ds).snapshot_sha256,
          "coverage_sha256":coverage_hash}
    ctx={"scope":"synthetic_fixture","route_id":"fixture.table_summary","source_sha256":"b"*64,
         "snapshot_sha256":coverage_hash,"epoch":1,"route_state":"declared","permission":"synthetic_read",
         "source_reviewed":True,"unique":True}
    req={"route_id":ctx["route_id"],"source_sha256":ctx["source_sha256"],"snapshot_sha256":coverage_hash,
         "epoch":1,"mode":"plan","nonce":"c"*32}
    return dict(query="summarize table",descriptors=ds,coverage_rows=rows,source_commit=SOURCE,
                expected_pins=pins,context=ctx,request=req,raw=RAW,schema=SCHEMA)

class Workflow(unittest.TestCase):
    def check(self,values):
        r=workflow.review(**values)
        self.assertFalse(r["execution_authorized"])
        self.assertFalse(r["invocation_authorized"])
        self.assertFalse(r["promotion_authorized"])
        return r
    def test_positive_cross_binding_and_direct_oracle(self):
        f=fixture();r=self.check(f)
        self.assertEqual(r["status"],"PLAN_ONLY")
        self.assertEqual(r["selected_id"],1)
        self.assertEqual(r["plan"],policy.build_plan(f["context"],f["request"],RAW,SCHEMA))
        self.assertEqual(r["independent_execution_verified"],None)
        self.assertIn("Execution authorization: NO",workflow.summary(r))
    def test_stale_descriptor_or_coverage_denies_before_policy(self):
        for key in ("descriptor_sha256","coverage_sha256"):
            f=fixture();f["expected_pins"][key]="d"*64
            with patch.object(policy,"build_plan") as build:
                r=self.check(f);self.assertEqual(r["reason"],"SNAPSHOT_PIN_MISMATCH");build.assert_not_called()
    def test_independently_valid_but_wrong_route_denies(self):
        f=fixture();f["context"]["route_id"]="fixture.other";f["request"]["route_id"]="fixture.other"
        self.assertEqual(policy.build_plan(f["context"],f["request"],RAW,SCHEMA)["status"],"PLAN_ONLY")
        with patch.object(policy,"build_plan") as build:
            r=self.check(f);self.assertEqual(r["reason"],"CANDIDATE_ROUTE_MISMATCH");build.assert_not_called()
    def test_cross_snapshot_context_mismatch_denies_even_if_direct_policy_passes(self):
        f=fixture();f["context"]["snapshot_sha256"]="d"*64;f["request"]["snapshot_sha256"]="d"*64
        self.assertEqual(policy.build_plan(f["context"],f["request"],RAW,SCHEMA)["status"],"PLAN_ONLY")
        with patch.object(policy,"build_plan") as build:
            r=self.check(f);self.assertEqual(r["reason"],"COVERAGE_CONTEXT_MISMATCH");build.assert_not_called()
    def test_ambiguous_or_unknown_discovery_clears_prior_plan(self):
        good=self.check(fixture());self.assertIsNotNone(good["plan"])
        for mode in ("unknown","tie"):
            f=fixture()
            if mode=="unknown":f["query"]="no result anywhere"
            else:
                f["descriptors"][1]["aliases"]=["summarize table"]
                f["expected_pins"]["descriptor_sha256"]=intent.prepare(f["descriptors"]).snapshot_sha256
            with patch.object(policy,"build_plan") as build:
                r=self.check(f);self.assertEqual(r["reason"],"DISCOVERY_ABSTAINED");build.assert_not_called()
                self.assertIsNone(r["plan"]);self.assertIn("Plan: none",workflow.summary(r))
    def test_coverage_evidence_state_never_laundered(self):
        for state in ("blocked","missing_evidence","reference","host_declaration"):
            f=fixture();f["coverage_rows"][0]["state"]=state
            f["expected_pins"]["coverage_sha256"]=coverage.report(f["coverage_rows"],SOURCE)["source_bound_sha256"]
            f["context"]["snapshot_sha256"]=f["request"]["snapshot_sha256"]=f["expected_pins"]["coverage_sha256"]
            with patch.object(policy,"build_plan") as build:
                r=self.check(f);self.assertEqual(r["reason"],"COVERAGE_REVIEW_REQUIRED");build.assert_not_called()
    def test_policy_and_wire_refusal_no_plan(self):
        f=fixture();f["context"]["permission"]="unknown"
        r=self.check(f);self.assertEqual(r["reason"],"MISSING_PERMISSION");self.assertIsNone(r["plan"])
        f=fixture();f["raw"]='{"count":true}'
        r=self.check(f);self.assertEqual(r["reason"],"WIRE_REFUSED");self.assertIsNone(r["plan"])
    def test_summary_does_not_certify_tampered_authority_flags(self):
        r=self.check(fixture())
        for bad in (dict(r,execution_authorized=True),dict(r,plan=dict(r["plan"],invocation_authorized=True)),
                    dict(r,plan=dict(r["plan"],plan_sha256="not a hash"))):
            text=workflow.summary(bad)
            self.assertIn("Plan: none",text)
            self.assertIn("Execution authorization: NO",text)
    def test_duplicate_invalid_input_refused(self):
        f=fixture();f["coverage_rows"].append(f["coverage_rows"][0])
        r=self.check(f);self.assertEqual(r["reason"],"INVALID_SYNTHETIC_INPUT")
        self.assertIsNone(r["plan"])
