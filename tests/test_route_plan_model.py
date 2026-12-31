"""Finite, independent lifecycle oracle for synthetic plan review (no dispatch)."""
from collections import Counter
from itertools import product
from pathlib import Path
import hashlib
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from route_plan_ledger import SyntheticPlanLedger

CTX={"scope":"synthetic_fixture","route_id":"fixture.read","source_sha256":"a"*64,
     "snapshot_sha256":"b"*64,"epoch":1,"route_state":"declared","permission":"synthetic_read",
     "source_reviewed":True,"unique":True}
BASE={k:CTX[k] for k in ("route_id","source_sha256","snapshot_sha256","epoch")}
SCHEMA={"count":{"kind":"integer","required":True,"nullable":False}}
RAW='{"count":1}'
ACTIONS=("issue:A","issue:B","consume:A","consume:B","cancel:A","cancel:B",
         "forged:A","changed:A","blocked:B","stale:A")
NONCES={"A":"c"*32,"B":"d"*32}
TERMINAL={"consumed":"PLAN_ALREADY_CONSUMED","cancelled":"PLAN_CANCELLED","expired":"PLAN_EXPIRED"}

class Reference:
    """Independent finite record state transition model, not an executor."""
    def __init__(self):
        self.clock=None
        self.states={}
    def event(self, action, tick):
        op,key=action.split(":")
        if op=="stale":tick-=2
        if tick<0:return "REFUSED:INVALID_CLOCK"
        if self.clock is not None and tick<self.clock:return "REFUSED:CLOCK_REGRESSION"
        self.clock=tick
        state=self.states.get(key)
        if op=="issue":
            if state is not None:return "REFUSED:NONCE_ALREADY_SEEN"
            self.states[key]=("issued",tick+2)
            return "PLAN_ISSUED"
        if state is None or op=="forged":return "REFUSED:PLAN_MISMATCH"
        phase,expiry=state
        if phase in TERMINAL:return "REFUSED:"+TERMINAL[phase]
        if tick>=expiry:
            self.states[key]=("expired",expiry)
            return "REFUSED:PLAN_EXPIRED"
        if op=="changed":return "REFUSED:PLAN_MISMATCH"
        if op=="blocked":return "REFUSED:ROUTE_STATE"
        if op=="cancel":
            self.states[key]=("cancelled",expiry)
            return "PLAN_CANCELLED"
        self.states[key]=("consumed",expiry)
        return "SYNTHETIC_REVIEW_CONSUMED"

def trace(sequence, ledger_type=SyntheticPlanLedger):
    ledger=ledger_type()
    model=Reference()
    receipts={}
    outcomes=[]
    for step,action in enumerate(sequence):
        op,key=action.split(":")
        expected=model.event(action,step)
        req=dict(BASE,mode="plan",nonce=NONCES[key])
        tick=step-2 if op=="stale" else step
        if op=="issue":
            actual=ledger.issue(CTX,req,RAW,SCHEMA,tick=tick,ttl=2)
            if actual["status"]=="PLAN_ISSUED":receipts[key]=actual
        elif op=="cancel":
            actual=ledger.cancel(receipts.get(key,{}),tick=tick)
        else:
            receipt=receipts.get(key,{})
            if op=="forged":receipt=dict(receipt,execution_authorized=True)
            actual=ledger.consume(receipt,dict(CTX,route_state="blocked") if op=="blocked" else CTX,
                                  req,'{"count":2}' if op=="changed" else RAW,SCHEMA,tick=tick)
        observed="REFUSED:"+str(actual.get("reason")) if actual["status"]=="REFUSED" else actual["status"]
        if expected!=observed:
            raise AssertionError((sequence,step,expected,observed))
        if actual["execution_authorized"] is not False or actual["invocation_authorized"] is not False or actual["mock_result_count"]!=0:
            raise AssertionError("authority escaped synthetic plan review")
        outcomes.append(observed)
    return outcomes

class ModelCheck(unittest.TestCase):
    def test_all_four_event_interleavings_agree_with_independent_model(self):
        counts=Counter()
        digest=hashlib.sha256()
        for seq in product(ACTIONS,repeat=4):
            out=trace(seq)
            counts.update(out)
            digest.update(json.dumps([seq,out],separators=(",",":")).encode()+b"\n")
        self.assertEqual(sum(counts.values()),40000)
        self.assertEqual(set(counts),{"PLAN_ISSUED","SYNTHETIC_REVIEW_CONSUMED","PLAN_CANCELLED",
                         "REFUSED:NONCE_ALREADY_SEEN","REFUSED:PLAN_MISMATCH","REFUSED:PLAN_EXPIRED",
                         "REFUSED:PLAN_ALREADY_CONSUMED","REFUSED:PLAN_CANCELLED",
                         "REFUSED:CLOCK_REGRESSION","REFUSED:INVALID_CLOCK","REFUSED:ROUTE_STATE"})
        # Keep the ordinary verifier log grammar strict. The prior exact
        # independently replayed semantic trace is now asserted, not printed.
        self.assertEqual(digest.hexdigest(),
            "59e4ea67ba5af0827f5e590f7790efe348f7033b901db385338bb2b835537f1d")
        self.assertEqual(dict(counts),{
            "PLAN_CANCELLED":542,"PLAN_ISSUED":6878,"REFUSED:CLOCK_REGRESSION":1800,
            "REFUSED:INVALID_CLOCK":2000,"REFUSED:NONCE_ALREADY_SEEN":1122,
            "REFUSED:PLAN_ALREADY_CONSUMED":179,"REFUSED:PLAN_CANCELLED":175,
            "REFUSED:PLAN_EXPIRED":1389,"REFUSED:PLAN_MISMATCH":25076,
            "REFUSED:ROUTE_STATE":271,"SYNTHETIC_REVIEW_CONSUMED":568})

    def test_oracle_detects_injected_replay_false_positive(self):
        class ReplayBroken(SyntheticPlanLedger):
            def consume(self,*a,**kw):
                r=super().consume(*a,**kw)
                if r.get("reason")=="PLAN_ALREADY_CONSUMED":
                    return dict(r,status="SYNTHETIC_REVIEW_CONSUMED",reason=None)
                return r
        with self.assertRaisesRegex(AssertionError,"PLAN_ALREADY_CONSUMED"):
            trace(("issue:A","consume:A","consume:A"),ReplayBroken)

    def test_oracle_detects_injected_cancel_replay_false_positive(self):
        class CancelBroken(SyntheticPlanLedger):
            def cancel(self,*a,**kw):
                r=super().cancel(*a,**kw)
                if r.get("reason")=="PLAN_CANCELLED":
                    return dict(r,status="PLAN_CANCELLED",reason=None)
                return r
        with self.assertRaisesRegex(AssertionError,"REFUSED:PLAN_CANCELLED"):
            trace(("issue:A","cancel:A","cancel:A"),CancelBroken)
