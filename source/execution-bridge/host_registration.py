"""One-shot operator-mediated host adapter registration.

Host-side library only, not a remotely exposed MCP action. Callback authenticity and
owner approval are premises of a trusted local application, not proved by a JSON
boolean from the model. No arbitrary network dispatch, connector discovery, secrets,
provider auth, automatic fallback, or installation occurs here.
"""
from dataclasses import dataclass
from threading import RLock
import math
import re
import secrets
import time
import hmac
from host_negotiation import (Rejected, POLICIES, PUBLIC_FALLBACKS, exact_name, _safe_target,
    _index, _upstream_args, _result_projection, HostGrant, sha256, HEX)

ID=re.compile(r"[A-Za-z0-9_.-]{1,80}",re.ASCII)
GEN=re.compile(r"[A-Za-z0-9_.-]{1,120}",re.ASCII)
TTL=300
CAP=128
REVIEW_ID=re.compile(r"[a-f0-9]{48}",re.ASCII)

def identifier(v,pattern=ID):
    if not isinstance(v,str) or not pattern.fullmatch(v):raise Rejected("invalid identity")
    return v

def equal(a,b):
    return isinstance(a,str) and isinstance(b,str) and hmac.compare_digest(a,b)

@dataclass(frozen=True)
class LocalAdapter:
    """Trusted operator supplies these callbacks, never from a model request."""
    adapter_id:str
    session_id:str
    snapshot:object
    invoke:object
    def __post_init__(self):
        identifier(self.adapter_id);identifier(self.session_id)
        if not callable(self.snapshot) or not callable(self.invoke):raise Rejected("trusted callbacks required")

class OneShotRegistry:
    def __init__(self, *, clock=time.monotonic):
        if not callable(clock):raise Rejected("monotonic clock required")
        self._clock=clock;self._last=None;self._lock=RLock();self._adapters={};self._requests={}
        self._sequence=0
    def _now(self):
        n=self._clock()
        if type(n) not in (float,int) or not math.isfinite(n) or (self._last is not None and n<self._last):
            raise Rejected("invalid or backwards clock")
        self._last=n
        return n
    def _prune(self,n):
        # IDs are random and never reused. Expired entries can be removed safely.
        for key in list(self._requests):
            if self._requests[key]["expires"]<=n:self._requests.pop(key)
    def register(self, adapter):
        with self._lock:
            if type(adapter) is not LocalAdapter or adapter.adapter_id in self._adapters or len(self._adapters)>=CAP:
                raise Rejected("duplicate or invalid adapter")
            self._now()
            self._sequence+=1
            self._adapters[adapter.adapter_id]=(adapter,self._sequence)
    def disconnect(self,adapter_id):
        with self._lock:
            self._adapters.pop(identifier(adapter_id),None)
            for state in self._requests.values():
                if state["adapter_id"]==adapter_id and state["state"] in ("PENDING","APPROVED"):
                    state["state"]="REVOKED"
    def _snapshot(self,adapter):
        # Snapshot must come from registered adapter, no request-supplied schema.
        snap=adapter.snapshot()
        if not isinstance(snap,dict) or set(snap)!={"session_id","generation","connection","declarations"}:
            raise Rejected("invalid snapshot envelope")
        if snap["session_id"]!=adapter.session_id or snap["connection"]!="OWNER_CONNECTED":
            raise Rejected("wrong or disconnected host session")
        gen=identifier(snap["generation"],GEN)
        rows=snap["declarations"]
        if not isinstance(rows,list) or sum(len(r.get("declaration") or "") if isinstance(r,dict) and isinstance(r.get("declaration"),str) else 0 for r in rows)>16_000_000:
            raise Rejected("snapshot declaration byte budget exceeded")
        declarations=_index(rows)
        # Scope is exact full visible inventory; no hidden merge from historical catalog.
        return gen,declarations,sha256(sorted(declarations.items()))
    def request_review(self,adapter_id,tool,target,reviewed_fingerprint,ttl=120):
        with self._lock:
            n=self._now();self._prune(n)
            if len(self._requests)>=CAP:raise Rejected("review capacity reached")
            if type(ttl) not in (int,float) or not math.isfinite(ttl) or not 0<ttl<=TTL:raise Rejected("invalid review TTL")
            a,serial=self._adapters.get(identifier(adapter_id),(None,None))
            if a is None:raise Rejected("adapter not registered")
            exact_name(tool);_safe_target(target)
            if tool not in POLICIES or target not in POLICIES[tool]["targets"]:raise Rejected("no reviewed exact public probe policy")
            if not isinstance(reviewed_fingerprint,str) or not HEX.fullmatch(reviewed_fingerprint):raise Rejected("reviewed fingerprint required")
            gen,d,snapshot_sha=self._snapshot(a)
            if self._adapters.get(adapter_id)!=(a,serial) or self._now()>=n+ttl:raise Rejected("registration changed or expired during discovery")
            if not equal(d.get(tool),reviewed_fingerprint):raise Rejected("declaration missing or drifted")
            # Only derived reviewed args, never arbitrary model-supplied tool arguments.
            g=HostGrant(tool,target,reviewed_fingerprint,a.session_id,n+ttl)
            upstream=_upstream_args(g)
            review_id=secrets.token_hex(24)
            review={"review_id":review_id,"adapter_id":adapter_id,"registration_serial":serial,
                "session_id":a.session_id,"generation":gen,"inventory_sha256":snapshot_sha,
                "tool_name":tool,"target":target,"declaration_sha256":reviewed_fingerprint,
                "input_sha256":sha256(upstream),"expires":n+ttl,"one_shot":True,
                "scope":POLICIES[tool]["scope"],"automatic_fallback":False}
            digest=sha256(review)
            self._requests[review_id]={**review,"review_sha256":digest,"state":"PENDING"}
            return {**review,"review_sha256":digest,"status":"REVIEW_REQUIRED"}
    def _fresh(self,state,n):
        if state["expires"]<=n:raise Rejected("review expired")
        a,serial=self._adapters.get(state["adapter_id"],(None,None))
        if a is None or serial!=state["registration_serial"] or a.session_id!=state["session_id"]:
            raise Rejected("adapter identity changed")
        gen,d,snapshot_sha=self._snapshot(a)
        if self._adapters.get(state["adapter_id"])!=(a,serial) or state["state"] not in ("PENDING","APPROVED"):raise Rejected("registration revoked during snapshot")
        if gen!=state["generation"] or not equal(snapshot_sha,state["inventory_sha256"]) or not equal(d.get(state["tool_name"]),state["declaration_sha256"]):
            raise Rejected("connection generation or exact declaration changed")
        return a
    def approve_local(self,review_id,review_sha256, *, explicitly_confirmed):
        """Call only behind the host's actual operator confirmation UI."""
        with self._lock:
            n=self._now();self._prune(n)
            state=self._requests.get(identifier(review_id,REVIEW_ID))
            if state is None or state["state"]!="PENDING" or explicitly_confirmed is not True or not equal(state["review_sha256"],review_sha256):
                raise Rejected("no pending review or exact confirmation")
            try:
                self._fresh(state,n)
                # Callback may be slow; enforce time again before grant transition.
                if self._now()>=state["expires"]:raise Rejected("expired during review")
            except Exception:
                state["state"]="REVOKED";raise Rejected("connection changed during review") from None
            state["state"]="APPROVED"
            return {"review_id":review_id,"status":"APPROVED_ONCE","review_sha256":review_sha256}
    def revoke(self,review_id):
        with self._lock:
            state=self._requests.get(identifier(review_id,REVIEW_ID))
            if state and state["state"] in ("PENDING","APPROVED"):state["state"]="REVOKED"
    def execute_once(self,review_id,review_sha256):
        # Lock claims before release, so concurrent execute/replay can never invoke twice.
        receipt={"review_id":review_id if isinstance(review_id,str) and re.fullmatch(r"[a-f0-9]{48}",review_id) else None,
                 "verified_provider_execution":False,"automatic_fallback":False,"attempted":False}
        try:
            with self._lock:
                n=self._now();self._prune(n)
                s=self._requests.get(review_id)
                if s is None or s["state"]!="APPROVED" or not equal(s["review_sha256"],review_sha256):raise Rejected("not approved")
                try:
                    a=self._fresh(s,n)
                    g=HostGrant(s["tool_name"],s["target"],s["declaration_sha256"],s["session_id"],s["expires"])
                    args=_upstream_args(g)
                    if not equal(sha256(args),s["input_sha256"]) or self._now()>=s["expires"]:raise Rejected("input changed or expired")
                except Exception:
                    s["state"]="REVOKED";raise
                # Dispatch started/claimed; later revocation cannot unsend this call.
                s["state"]="CONSUMED";receipt.update(attempted=True,tool_name=s["tool_name"],
                    declaration_sha256=s["declaration_sha256"],input_sha256=s["input_sha256"],
                    generation=s["generation"],review_sha256=s["review_sha256"])
        except Exception:
            return {**receipt,"status":"REFUSED"}
        try:
            raw=a.invoke(g.tool_name,args)
            projection=_result_projection(g.tool_name,raw,g.target)
            return {**receipt,"status":"HOST_CALLBACK_SUCCEEDED","result":projection,"result_sha256":sha256(projection)}
        except Exception:
            return {**receipt,"status":"HOST_CALLBACK_FAILED","retry_authorized":False}
    @staticmethod
    def fallback_hint(tool):
        """Discovery only. Never triggers a fallback or claims equivalence."""
        exact_name(tool)
        route=PUBLIC_FALLBACKS.get(tool)
        return {"exact_host_tool":tool,"public_route":route,"equivalent":False,
                "authorized":False,"automatic_dispatch":False,
                "status":"SEPARATE_NARROW_PUBLIC_OPTION" if route else "NO_REVIEWED_FALLBACK"}
