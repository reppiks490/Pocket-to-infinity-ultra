"""Synthetic flat JSON interoperability contract, plan-only, no dispatch.

Integer fields require a lexical JSON integer token within the JS safe range.
Number fields declare approximate IEEE-754 semantics, not decimal exactness.
The caller must choose an explicit schema; this is not a native tool schema.
"""
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math

MAX_WIRE_BYTES=65536
MAX_FIELDS=128
MAX_SAFE_INTEGER=2**53-1
KINDS={"integer","number","string","boolean"}

class _Invalid(ValueError):
    pass

def _digest(data):
    return hashlib.sha256(data).hexdigest()

def _reason(reason):
    raise _Invalid(reason)

def _unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:_reason("INVALID_JSON")
        out[key]=value
    return out

def _int(token):
    if len(token)>32 or token=="-0":_reason("UNSAFE_INTEGER")
    return int(token)

def _decimal(token):
    if len(token)>128:_reason("INVALID_NUMBER")
    return Decimal(token)

def _text(value):
    if type(value) is not str:_reason("TYPE_MISMATCH")
    try:value.encode("utf-8")
    except UnicodeError:_reason("INVALID_UNICODE")

def _check_schema(schema):
    if type(schema) is not dict or not 1<=len(schema)<=MAX_FIELDS:_reason("INVALID_SCHEMA")
    for field,rule in schema.items():
        if type(field) is not str or not field or len(field)>128:_reason("INVALID_SCHEMA")
        _text(field)
        if type(rule) is not dict or len(rule)!=3 or any(type(k) is not str or k not in {"kind","required","nullable"} for k in rule):_reason("INVALID_SCHEMA")
        if type(rule["kind"]) is not str or rule["kind"] not in KINDS:_reason("INVALID_SCHEMA")
        if type(rule["required"]) is not bool or type(rule["nullable"]) is not bool:_reason("INVALID_SCHEMA")
    return _digest(json.dumps(schema,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8"))

def check_wire(raw,schema):
    """Return shape evidence only; never echo arguments or grant invocation."""
    out={"status":"REFUSED","scope":"synthetic_flat_wire_shape_only",
         "execution_authorized":False,"invocation_authorized":False,
         "schema_sha256":None,"wire_sha256":None}
    try:
        out["schema_sha256"]=_check_schema(schema)
        if type(raw) not in (str,bytes):_reason("INVALID_JSON")
        if len(raw)>MAX_WIRE_BYTES:_reason("INPUT_LIMIT")
        try:
            data=raw.encode("utf-8") if type(raw) is str else raw
            if len(data)>MAX_WIRE_BYTES:_reason("INPUT_LIMIT")
            text=data.decode("utf-8")
        except UnicodeError:_reason("INVALID_UNICODE")
        out["wire_sha256"]=_digest(data)
        parsed=json.loads(text,object_pairs_hook=_unique,parse_int=_int,
                          parse_float=_decimal,parse_constant=lambda _: _reason("INVALID_NUMBER"))
        if type(parsed) is not dict:_reason("INVALID_JSON")
        if set(parsed)-set(schema):_reason("UNKNOWN_FIELD")
        if any(rule["required"] and key not in parsed for key,rule in schema.items()):_reason("MISSING_FIELD")
        for key,value in parsed.items():
            rule=schema[key]
            if value is None:
                if not rule["nullable"]:_reason("NULL_NOT_ALLOWED")
                continue
            kind=rule["kind"]
            if kind=="string":_text(value)
            elif kind=="boolean":
                if type(value) is not bool:_reason("TYPE_MISMATCH")
            elif kind=="integer":
                if type(value) is not int:_reason("TYPE_MISMATCH")
                if abs(value)>MAX_SAFE_INTEGER:_reason("UNSAFE_INTEGER")
            else:
                if type(value) not in (int,Decimal):_reason("TYPE_MISMATCH")
                if type(value) is int and abs(value)>MAX_SAFE_INTEGER:_reason("UNSAFE_INTEGER")
                number=float(value)
                if not math.isfinite(number) or (number==0 and (value!=0 or
                        (type(value) is Decimal and value.is_signed()))):_reason("INVALID_NUMBER")
        out["status"]="SHAPE_CHECKED"
        out["reason"]=None
    except _Invalid as exc:
        out["reason"]=str(exc)
    except (ValueError,TypeError,OverflowError,InvalidOperation,RecursionError):
        out["reason"]="INVALID_JSON"
    return out
