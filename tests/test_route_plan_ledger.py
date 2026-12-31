"""Synthetic bounded plan lifecycle, no external runtime or permission."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import route_plan_ledger as ledger
CTX={"scope":"synthetic_fixture","route_id":"fixture.read","source_sha256":"a"*64,
     "snapshot_sha256":"b"*64,"epoch":1,"route_state":"declared","permission":"synthetic_read",
     "source_reviewed":True,"unique":True}
REQ={"route_id":"fixture.read","source_sha256":"a"*64,"snapshot_sha256":"b"*64,
     "epoch":1,"mode":"plan","nonce":"c"*32}
SCHEMA={"count":{"kind":"integer","required":True,"nullable":False}}
RAW='{"count":1}'

class Ledger(unittest.TestCase):
    def setUp(self):self.l=ledger.SyntheticPlanLedger()
    def issue(self,tick=10,ttl=5,ctx=CTX,req=REQ,raw=RAW):
        r=self.l.issue(ctx,req,raw,SCHEMA,tick=tick,ttl=ttl)
        self.assertFalse(r["execution_authorized"]);return r
    def consume(self,p,tick=11,ctx=CTX,req=REQ,raw=RAW):
        r=self.l.consume(p,ctx,req,raw,SCHEMA,tick=tick)
        self.assertFalse(r["execution_authorized"]);self.assertFalse(r["invocation_authorized"]);return r
    def test_single_consume_and_replay(self):
        p=self.issue();self.assertEqual(p["status"],"PLAN_ISSUED")
        self.assertEqual(self.consume(p)["status"],"SYNTHETIC_REVIEW_CONSUMED")
        self.assertEqual(self.consume(p)["reason"],"PLAN_ALREADY_CONSUMED")
    def test_nonce_cannot_be_reused_for_changed_payload(self):
        p=self.issue()
        self.assertEqual(self.issue(tick=11,raw='{"count":2}')["reason"],"NONCE_ALREADY_SEEN")
        self.assertEqual(self.consume(p,raw='{"count":2}')["reason"],"PLAN_MISMATCH")
        self.assertEqual(self.consume(p)["status"],"SYNTHETIC_REVIEW_CONSUMED")
    def test_expired_and_clock_regression_refuse(self):
        p=self.issue()
        self.assertEqual(self.consume(p,tick=9)["reason"],"CLOCK_REGRESSION")
        self.assertEqual(self.consume(p,tick=15)["reason"],"PLAN_EXPIRED")
        self.assertEqual(self.consume(p,tick=16)["reason"],"PLAN_EXPIRED")
    def test_context_epoch_and_route_state_change(self):
        p=self.issue()
        self.assertEqual(self.consume(p,ctx=dict(CTX,epoch=2),req=dict(REQ,epoch=2))["reason"],"PLAN_MISMATCH")
        self.assertEqual(self.consume(p,ctx=dict(CTX,route_state="quarantined"))["reason"],"ROUTE_STATE")
    def test_tamper_and_false_type_equivalence_refused(self):
        p=self.issue()
        for forged in (dict(p,execution_authorized=0),dict(p,expires_at_tick=999),dict(p,issued_at_tick=True)):
            self.assertEqual(self.consume(forged)["reason"],"PLAN_MISMATCH")
    def test_cancel_is_terminal_and_nonce_stays_used(self):
        p=self.issue()
        self.assertEqual(self.l.cancel(p,tick=11)["status"],"PLAN_CANCELLED")
        self.assertEqual(self.consume(p)["reason"],"PLAN_CANCELLED")
        self.assertEqual(self.issue(tick=12,raw='{"count":2}')["reason"],"NONCE_ALREADY_SEEN")
    def test_capacity_and_integer_tick(self):
        from unittest.mock import patch
        self.assertEqual(self.issue(tick=True)["reason"],"INVALID_CLOCK")
        self.assertEqual(self.issue(ttl=0)["reason"],"INVALID_CLOCK")
        with patch.object(ledger,"MAX_PLANS",1):
            self.assertEqual(self.issue()["status"],"PLAN_ISSUED")
            self.assertEqual(self.issue(req=dict(REQ,nonce="d"*32))["reason"],"LEDGER_FULL")
