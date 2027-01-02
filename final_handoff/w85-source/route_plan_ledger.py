"""Single-writer synthetic plan lifecycle on explicit logical clock ticks.

No real authorization, execution, credentials, external effects, durable
storage, clock authority, concurrency safety or authenticated identity.
"""
import hashlib
import route_policy_proof as policy

MAX_PLANS=4096
MAX_TTL=60
MAX_TICK=2**53-1

def _denied(reason):
    return {"status":"REFUSED","reason":reason,"scope":"synthetic_fixture_only",
            "execution_authorized":False,"invocation_authorized":False,"mock_result_count":0}

def _same(a,b):
    return policy.ordinary_keys(a,b) and all(type(a[k]) is type(b[k]) and a[k]==b[k] for k in b)

class SyntheticPlanLedger:
    def __init__(self):
        self._plans={}
        self._last_tick=-1

    def _clock(self,tick):
        if type(tick) is not int or not 0<=tick<=MAX_TICK:return "INVALID_CLOCK"
        if tick<self._last_tick:return "CLOCK_REGRESSION"
        self._last_tick=tick
        return None

    def inspect(self,*,tick):
        """Project aggregate states at a caller tick without mutating anything."""
        if type(tick) is not int or not 0<=tick<=MAX_TICK:return _denied("INVALID_CLOCK")
        if tick<self._last_tick:return _denied("CLOCK_REGRESSION")
        counts={"issued_unexpired":0,"issued_past_deadline":0,
                "consumed":0,"cancelled":0,"expired":0}
        next_expiry=None
        for item in self._plans.values():
            state=item["state"]
            if state=="issued":
                deadline=item["receipt"]["expires_at_tick"]
                if tick>=deadline:counts["issued_past_deadline"]+=1
                else:
                    counts["issued_unexpired"]+=1
                    next_expiry=deadline if next_expiry is None else min(next_expiry,deadline)
            else:
                counts[state]+=1
        return {"status":"SYNTHETIC_LEDGER_VIEW","scope":"synthetic_fixture_only",
                "observed_at_tick":tick,"states":counts,
                "seen_nonce_count":len(self._plans),"remaining_nonce_slots":max(0,MAX_PLANS-len(self._plans)),
                "next_projected_expiry_tick":next_expiry,"clock_authenticated":False,
                "projected_read_only":True,"execution_authorized":False,"invocation_authorized":False,
                "mock_result_count":0}

    def issue(self,context,request,raw,schema,*,tick,ttl):
        if (type(ttl) is not int or not 1<=ttl<=MAX_TTL or type(tick) is not int
                or not 0<=tick<=MAX_TICK-ttl):return _denied("INVALID_CLOCK")
        fault=self._clock(tick)
        if fault:return _denied(fault)
        proof=policy.build_plan(context,request,raw,schema)
        if proof["status"]!="PLAN_ONLY":return proof
        nonce_hash=hashlib.sha256(request["nonce"].encode("ascii")).hexdigest()
        if nonce_hash in self._plans:return _denied("NONCE_ALREADY_SEEN")
        if len(self._plans)>=MAX_PLANS:return _denied("LEDGER_FULL")
        receipt={**proof,"status":"PLAN_ISSUED","nonce_sha256":nonce_hash,
                 "issued_at_tick":tick,"expires_at_tick":tick+ttl}
        self._plans[nonce_hash]={"receipt":dict(receipt),"binding":dict(proof),"state":"issued"}
        return receipt

    def _lookup(self,receipt,tick):
        fault=self._clock(tick)
        if fault:return None,_denied(fault)
        if type(receipt) is not dict or len(receipt)>32 or any(type(k) is not str for k in receipt):return None,_denied("PLAN_MISMATCH")
        nonce_hash=receipt.get("nonce_sha256")
        if type(nonce_hash) is not str:return None,_denied("PLAN_MISMATCH")
        item=self._plans.get(nonce_hash)
        if item is None or not _same(receipt,item["receipt"]):return None,_denied("PLAN_MISMATCH")
        if item["state"]!="issued":
            return None,_denied({"consumed":"PLAN_ALREADY_CONSUMED","cancelled":"PLAN_CANCELLED","expired":"PLAN_EXPIRED"}[item["state"]])
        if tick>=item["receipt"]["expires_at_tick"]:
            item["state"]="expired";return None,_denied("PLAN_EXPIRED")
        return item,None

    def consume(self,receipt,context,request,raw,schema,*,tick):
        item,fault=self._lookup(receipt,tick)
        if fault:return fault
        proof=policy.build_plan(context,request,raw,schema)
        if proof["status"]!="PLAN_ONLY":return proof
        if not _same(proof,item["binding"]):return _denied("PLAN_MISMATCH")
        item["state"]="consumed"
        return {**item["receipt"],"status":"SYNTHETIC_REVIEW_CONSUMED","mock_result_count":0}

    def cancel(self,receipt,*,tick):
        item,fault=self._lookup(receipt,tick)
        if fault:return fault
        item["state"]="cancelled"
        return {**item["receipt"],"status":"PLAN_CANCELLED","mock_result_count":0}
