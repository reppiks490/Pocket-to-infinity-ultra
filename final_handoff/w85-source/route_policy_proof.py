"""Synthetic plan/receipt identity proof, deliberately incapable of dispatch.

No callable backend, provider, host or runtime exists here. The sole positive
consumer result is a constant synthetic read shape. Context and replay ledger
are supplied test fixtures, not evidence of a real authenticated grant.
"""
import hashlib
import json
import re
from route_wire_contract import check_wire

HASH=re.compile(r"[0-9a-f]{64}\Z")
NONCE=re.compile(r"[0-9a-f]{32}\Z")
ROUTE=re.compile(r"fixture\.[A-Za-z0-9_.-]{1,100}\Z")
CTX_KEYS={"scope","route_id","source_sha256","snapshot_sha256","epoch","route_state",
          "permission","source_reviewed","unique"}
REQ_KEYS={"route_id","source_sha256","snapshot_sha256","epoch","mode","nonce"}
MAX_LEDGER=4096

def _match(pattern,x):return type(x) is str and pattern.fullmatch(x) is not None
def _epoch(x):return type(x) is int and 0<=x<2**53
def _canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def _sha(x):return hashlib.sha256(_canonical(x)).hexdigest()

def ordinary_keys(value,expected):
    return (type(value) is dict and len(value)==len(expected) and
            all(type(key) is str and key in expected for key in value))

def _denied(reason):
    return {"status":"REFUSED","reason":reason,"scope":"synthetic_fixture_only",
            "execution_authorized":False,"invocation_authorized":False,"mock_result_count":0}

def build_plan(context,request,raw,schema):
    if not ordinary_keys(context,CTX_KEYS) or type(context["scope"]) is not str or context["scope"]!="synthetic_fixture":
        return _denied("INVALID_CONTEXT")
    if not (_match(ROUTE,context["route_id"]) and _match(HASH,context["source_sha256"]) and
            _match(HASH,context["snapshot_sha256"]) and _epoch(context["epoch"]) and
            type(context["source_reviewed"]) is bool and type(context["unique"]) is bool and
            type(context["route_state"]) is str and type(context["permission"]) is str):
        return _denied("INVALID_CONTEXT")
    if not ordinary_keys(request,REQ_KEYS) or not (
            _match(ROUTE,request["route_id"]) and _match(HASH,request["source_sha256"]) and
            _match(HASH,request["snapshot_sha256"]) and _epoch(request["epoch"]) and
            _match(NONCE,request["nonce"]) and type(request["mode"]) is str):
        return _denied("INVALID_REQUEST")
    if request["mode"]!="plan":return _denied("MODE_DENIED")
    if not context["source_reviewed"]:return _denied("UNKNOWN_SOURCE")
    if not context["unique"]:return _denied("AMBIGUOUS_ROUTE")
    if context["route_state"]!="declared":return _denied("ROUTE_STATE")
    if context["permission"]!="synthetic_read":return _denied("MISSING_PERMISSION")
    if any(request[key]!=context[key] for key in ("route_id","source_sha256","snapshot_sha256","epoch")):
        return _denied("IDENTITY_OR_VERSION_MISMATCH")
    wire=check_wire(raw,schema)
    if wire["status"]!="SHAPE_CHECKED":return _denied("WIRE_REFUSED")
    binding={"request":request,"context":context,"wire":wire["wire_sha256"],"schema":wire["schema_sha256"]}
    return {"status":"PLAN_ONLY","reason":None,"scope":"synthetic_fixture_only","mode":"plan",
            "source_sha256":context["source_sha256"],"snapshot_sha256":context["snapshot_sha256"],
            "route_sha256":_sha(context["route_id"]),"epoch":context["epoch"],
            "wire_sha256":wire["wire_sha256"],"schema_sha256":wire["schema_sha256"],
            "plan_sha256":_sha(binding),"execution_authorized":False,"invocation_authorized":False,
            "mock_result_count":0}

def consume_plan(plan,context,request,raw,schema,used_plans):
    expected=build_plan(context,request,raw,schema)
    if expected["status"]!="PLAN_ONLY":return expected
    if not ordinary_keys(plan,expected):return _denied("PLAN_MISMATCH")
    # Exact scalar types prevent Python bool/int equality from masking a
    # changed receipt. Validate types before encoding/canonical comparison.
    if any(type(plan[key]) is not type(expected[key]) or plan[key]!=expected[key] for key in expected):
        return _denied("PLAN_MISMATCH")
    if type(used_plans) is not set or len(used_plans)>=MAX_LEDGER or any(not _match(HASH,x) for x in used_plans):
        return _denied("LEDGER_UNAVAILABLE")
    if expected["plan_sha256"] in used_plans:return _denied("REPLAYED_PLAN")
    used_plans.add(expected["plan_sha256"])
    return {**expected,"status":"SYNTHETIC_READ_SHAPE_ONLY","mock_result_count":1}
