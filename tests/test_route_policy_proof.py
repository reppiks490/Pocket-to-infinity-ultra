"""Synthetic decision table: no runtime, broker, actual permission or backend."""
import copy,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import route_policy_proof as policy

CTX={"scope":"synthetic_fixture","route_id":"fixture.read","source_sha256":"a"*64,
     "snapshot_sha256":"b"*64,"epoch":1,"route_state":"declared","permission":"synthetic_read",
     "source_reviewed":True,"unique":True}
REQ={"route_id":"fixture.read","source_sha256":"a"*64,"snapshot_sha256":"b"*64,
     "epoch":1,"mode":"plan","nonce":"c"*32}
SCHEMA={"count":{"kind":"integer","required":True,"nullable":False}}
RAW='{"count":1}'

class PolicyProof(unittest.TestCase):
    def plan(self,ctx=CTX,req=REQ,raw=RAW):
        r=policy.build_plan(ctx,req,raw,SCHEMA)
        self.assertFalse(r["execution_authorized"])
        self.assertFalse(r["invocation_authorized"])
        return r
    def test_positive_plan_and_synthetic_replay_denial(self):
        plan=self.plan()
        self.assertEqual(plan["status"],"PLAN_ONLY")
        used=set()
        result=policy.consume_plan(plan,CTX,REQ,RAW,SCHEMA,used)
        self.assertEqual(result["status"],"SYNTHETIC_READ_SHAPE_ONLY")
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["invocation_authorized"])
        again=policy.consume_plan(plan,CTX,REQ,RAW,SCHEMA,used)
        self.assertEqual(again["reason"],"REPLAYED_PLAN")
        self.assertEqual(again["mock_result_count"],0)
    def test_denial_table_no_mock_result(self):
        for changes,reason in [
            ({"route_state":"blocked"},"ROUTE_STATE"),
            ({"route_state":"quarantined"},"ROUTE_STATE"),
            ({"route_state":"unverified"},"ROUTE_STATE"),
            ({"permission":"unknown"},"MISSING_PERMISSION"),
            ({"source_reviewed":False},"UNKNOWN_SOURCE"),
            ({"unique":False},"AMBIGUOUS_ROUTE"),
            ({"scope":"production"},"INVALID_CONTEXT")]:
            with self.subTest(changes=changes):
                ctx=dict(CTX,**changes)
                denied=self.plan(ctx)
                self.assertEqual(denied["reason"],reason)
                self.assertEqual(denied["mock_result_count"],0)
                r=policy.consume_plan(denied,ctx,REQ,RAW,SCHEMA,set())
                self.assertEqual(r["mock_result_count"],0)
    def test_execute_and_stale_inputs_never_produce_mock_result(self):
        for req in [dict(REQ,mode="execute"),dict(REQ,epoch=2),dict(REQ,snapshot_sha256="d"*64),
                    dict(REQ,source_sha256="d"*64),dict(REQ,route_id="fixture.other")]:
            r=self.plan(req=req)
            self.assertEqual(r["status"],"REFUSED")
            self.assertEqual(r["mock_result_count"],0)
    def test_changed_arguments_or_schema_or_receipt_denied(self):
        plan=self.plan()
        for raw,schema,modified in [
            ('{"count":2}',SCHEMA,plan),
            (RAW,{"count":{"kind":"number","required":True,"nullable":False}},plan),
            (RAW,SCHEMA,dict(plan,execution_authorized=0)),
            (RAW,SCHEMA,dict(plan,plan_sha256="d"*64))]:
            r=policy.consume_plan(modified,CTX,REQ,raw,schema,set())
            self.assertEqual(r["reason"],"PLAN_MISMATCH")
            self.assertEqual(r["mock_result_count"],0)
    def test_policy_epoch_invalidates_old_plan(self):
        plan=self.plan()
        r=policy.consume_plan(plan,dict(CTX,epoch=2),dict(REQ,epoch=2),RAW,SCHEMA,set())
        self.assertEqual(r["reason"],"PLAN_MISMATCH")
    def test_wire_invalid_and_type_confusion_denied(self):
        self.assertEqual(self.plan(raw='{"count":true}')["reason"],"WIRE_REFUSED")
        for ctx in [dict(CTX,source_reviewed=1),dict(CTX,epoch=True),dict(CTX,unique="true")]:
            self.assertEqual(self.plan(ctx)["status"],"REFUSED")
    def test_missing_ledger_fails_closed(self):
        r=policy.consume_plan(self.plan(),CTX,REQ,RAW,SCHEMA,None)
        self.assertEqual(r["reason"],"LEDGER_UNAVAILABLE")
        self.assertEqual(r["mock_result_count"],0)
