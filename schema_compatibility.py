"""Directional compatibility and concrete counterexamples for flat synthetic wire schemas.

Old accepted request must remain accepted by new consumer; new result must
remain accepted by old consumer. No native manifest inference or authority.
"""
import hashlib
import json
import re
from route_wire_contract import check_wire, MAX_WIRE_BYTES

COMMIT=re.compile(r"[0-9a-f]{40}\Z")
SAMPLE={"integer":1,"number":0.5,"string":"synthetic","boolean":True}
MINIMAL={"integer":0,"number":0,"string":"","boolean":True}

def _require(ok,reason):
    if not ok:raise ValueError(reason)

def _source(value):
    _require(type(value) is str and COMMIT.fullmatch(value) is not None,"source commit claim required")

def _validated(contract):
    _require(type(contract) is dict and set(contract)=={"request","result"},"exact request/result schemas required")
    hashes={}
    for name in ("request","result"):
        schema=contract[name]
        probe=check_wire("{}",schema)
        _require(probe["schema_sha256"] is not None,"invalid explicit wire schema")
        # The schema digest alone does not establish feasibility. Required
        # keys with escaped control characters or long multibyte names can
        # exceed the wire ceiling even at the shortest legal field values.
        minimal={key:MINIMAL[rule["kind"]] for key,rule in schema.items() if rule["required"]}
        raw=json.dumps(minimal,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        _require(check_wire(raw,schema)["status"]=="SHAPE_CHECKED","schema has no bounded wire message")
        hashes[name]=probe["schema_sha256"]
    return hashes

def _field_digest(field):
    return hashlib.sha256(field.encode("utf-8")).hexdigest()

def _witness(source,destination,kind,field):
    obj={key:SAMPLE[rule["kind"]] for key,rule in source.items() if rule["required"]}
    if kind=="NULLABILITY_NARROWED":obj[field]=None
    elif kind in ("FIELD_REMOVED","TYPE_NARROWED_OR_CHANGED"):
        obj[field]=SAMPLE[source[field]["kind"]]
    elif kind=="FIELD_BECAME_REQUIRED":
        obj.pop(field,None)
    raw=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
    src=check_wire(raw,source);dst=check_wire(raw,destination)
    if src["reason"]=="INPUT_LIMIT":
        # Retain the established witness on ordinary inputs. A valid schema
        # near the byte bound can require shorter values to prove a break.
        obj={key:(None if value is None else MINIMAL[source[key]["kind"]])
             for key,value in obj.items()}
        if (kind=="TYPE_NARROWED_OR_CHANGED" and source[field]["kind"]=="number"
                and destination[field]["kind"]=="integer"):
            obj[field]=0.5
        raw=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        src=check_wire(raw,source);dst=check_wire(raw,destination)
        if src["reason"]=="INPUT_LIMIT":
            # All required keys, the discriminating optional key (if any),
            # shortest legal values and compact UTF-8 JSON delimiters form
            # a lower bound for this flat schema. Null is four bytes; the
            # shortest non-integer JSON number lexeme is three (e.g. 0.5).
            # Do not fabricate a valid witness or infer a schema outside
            # this model's wire limit.
            minimum=len(raw.encode("utf-8"))
            _require(minimum>MAX_WIRE_BYTES,"wire bound not independently established")
            return {"kind":kind,"field_sha256":_field_digest(field),
                    "status":"WIRE_UNREACHABLE","minimum_wire_bytes":minimum,
                    "wire_limit_bytes":MAX_WIRE_BYTES,"source_status":"REFUSED",
                    "source_reason":"INPUT_LIMIT","witness_sha256":None}
    _require(src["status"]=="SHAPE_CHECKED" and dst["status"]=="REFUSED","counterexample not independently established")
    return {"kind":kind,"field_sha256":_field_digest(field),
            "witness_sha256":src["wire_sha256"],"source_status":src["status"],
            "destination_status":dst["status"],"destination_reason":dst["reason"]}

def _subset(source,destination):
    changes=[]
    for key in sorted(source):
        a=source[key]
        if key not in destination:
            changes.append(("FIELD_REMOVED",key));continue
        b=destination[key]
        if not a["required"] and b["required"]:
            changes.append(("FIELD_BECAME_REQUIRED",key))
        if a["nullable"] and not b["nullable"]:
            changes.append(("NULLABILITY_NARROWED",key))
        if a["kind"]!=b["kind"] and not (a["kind"]=="integer" and b["kind"]=="number"):
            changes.append(("TYPE_NARROWED_OR_CHANGED",key))
    for key in sorted(destination.keys()-source.keys()):
        if destination[key]["required"]:changes.append(("REQUIRED_FIELD_ADDED",key))
    findings=[_witness(source,destination,kind,field) for kind,field in changes]
    unreachable=[x for x in findings if x.get("status")=="WIRE_UNREACHABLE"]
    issues=[x for x in findings if x.get("status")!="WIRE_UNREACHABLE"]
    return {"status":"INCOMPATIBLE" if issues else "SUBSET_CHECKED","breaking_count":len(issues),"issues":issues,
            "wire_unreachable_count":len(unreachable),"wire_unreachable_differences":unreachable}

def compare(old,new,old_source,new_source):
    _source(old_source);_source(new_source)
    oh,nh=_validated(old),_validated(new)
    request=_subset(old["request"],new["request"])
    result=_subset(new["result"],old["result"])
    return {"schema":"pocket.synthetic-flat-contract-diff/1",
            "status":"REVIEW_REQUIRED" if request["breaking_count"] or result["breaking_count"] else "SYNTHETIC_SUBSETS_CHECKED",
            "old_source_commit_claim":old_source,"new_source_commit_claim":new_source,
            "old_schema_sha256":oh,"new_schema_sha256":nh,
            "request":{"direction":"old_request_to_new_consumer",**request},
            "result":{"direction":"new_result_to_old_consumer",**result},
            "scope":"explicit_flat_wire_schema_model_only","source_authenticity_verified":False,
            "execution_authorized":False,"invocation_authorized":False}
