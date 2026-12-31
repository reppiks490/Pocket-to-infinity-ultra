"""E04: exactly L08 → explicit projection → L07 → L02, no general runner."""
from collections import Counter
import hashlib,json,math,sys
from pathlib import Path

PINS={
    "portable_lattice/l02/multiset_delta.py":"b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347",
    "portable_lattice/l07/foreign_key_audit.py":"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17",
    "portable_lattice/l08/crosswalk.py":"c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee",
}
L20_SHA256="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
def _verify_pins():
    root=Path(__file__).resolve().parents[3]
    for name,digest in PINS.items():
        try:raw=(root/name).read_bytes()
        except OSError:raise ValueError("reviewed_dependency_missing") from None
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("reviewed_dependency_mismatch")
_verify_pins()
from portable_lattice.l08 import crosswalk
from portable_lattice.l07 import foreign_key_audit
from portable_lattice.l02 import multiset_delta

MAX_INPUT_BYTES=2*1024*1024
MAX_INTEGER=(1<<53)-1

def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()
def _keys(v,names):
    if type(v) is not dict or set(v)!=names:raise ValueError("invalid_schema")
def _text(v,bound,nonblank=False):
    if type(v) is not str or len(v)>bound or (nonblank and not v.strip()):raise ValueError("invalid_text")
    try:
        if len(v.encode("utf-8","strict"))>bound:raise ValueError("invalid_text")
    except UnicodeEncodeError:raise ValueError("invalid_text") from None
    return v
def _scalar(v,category=False):
    if v is None:
        if category:raise ValueError("null_category")
    elif type(v) is bool:pass
    elif type(v) is int:
        if abs(v)>MAX_INTEGER:raise ValueError("unsafe_integer")
    elif type(v) is float:
        if not math.isfinite(v):raise ValueError("nonfinite")
        if v==0 and math.copysign(1,v)<0:raise ValueError("negative_zero")
    elif type(v) is str:_text(v,512 if category else 4096)
    else:raise ValueError("non_scalar")
    return _canon(v)
def _crosswalk_preflight(spec):
    _keys(spec,{"source_vocab","target_vocab","selected_version","cardinality","edges"})
    for name in ("source_vocab","target_vocab"):
        if type(spec[name]) is not list or len(spec[name])>1000:raise ValueError("invalid_vocab")
        for v in spec[name]:_scalar(v,True)
    _text(spec["selected_version"],512,True);_text(spec["cardinality"],512,True)
    edges=spec["edges"]
    if type(edges) is not list or len(edges)>10000:raise ValueError("invalid_edges")
    budget=0
    for e in edges:
        _keys(e,{"source","target","version"})
        budget+=len(_scalar(e["source"],True))+len(_scalar(e["target"],True))+len(_text(e["version"],512,True).encode("utf-8"))+48
        if budget>MAX_INPUT_BYTES:raise ValueError("crosswalk_too_large")
def _rows(rows,category,budget):
    if type(rows) is not list or len(rows)>1000:raise ValueError("invalid_rows")
    for row in rows:
        if type(row) is not dict or len(row)>64:raise ValueError("invalid_row")
        if category not in row:raise ValueError("missing_category")
        for k,v in row.items():
            _text(k,128);_scalar(v,k==category)
        budget-=len(_canon(row))
        if budget<0:raise ValueError("snapshot_too_large")
    return budget
def _counts(rows,field,vocab):
    cnt=Counter(_scalar(r[field],True) for r in rows)
    return [{"category":v,"count":cnt[k]} for k,v in sorted((_scalar(v,True),v) for v in vocab)]
def _stage(name,r):return {"stage":name,"sha256":_sha(r),"receipt":r}

def reconcile(request:dict)->dict:
    _keys(request,{"crosswalk","before","after","category_field","key_fields"})
    spec,before,after=request["crosswalk"],request["before"],request["after"]
    field=_text(request["category_field"],128,True);keys=request["key_fields"]
    if type(keys) is not list or not 1<=len(keys)<=8:raise ValueError("invalid_keys")
    for k in keys:_text(k,128,True)
    if len(set(keys))!=len(keys) or field in keys:raise ValueError("category_key_or_duplicate")
    _crosswalk_preflight(spec);_rows(after,field,_rows(before,field,1048576))
    if len(_canon(request))>MAX_INPUT_BYTES:raise ValueError("input_too_large")
    gate=crosswalk.audit(spec)
    if not gate["valid"]:raise ValueError("crosswalk_not_valid")
    mapping={_scalar(e["source"],True):e["target"] for e in spec["edges"] if e["version"]==spec["selected_version"]}
    projected=[]
    for row in before:
        k=_scalar(row[field],True)
        if k not in mapping:raise ValueError("unknown_source_category")
        copy=dict(row);copy[field]=mapping[k];projected.append(copy)
    vocab=[{"category":v} for v in spec["target_vocab"]]
    projected_fk=foreign_key_audit.audit(vocab,projected,["category"],[field])
    after_fk=foreign_key_audit.audit(vocab,after,["category"],[field])
    for check,rows in ((projected_fk,projected),(after_fk,after)):
        if check["counts"]["parents"]["unique"]!=len(vocab) or check["counts"]["children"]["valid"]!=len(rows):
            raise ValueError("target_reference_invalid")
    delta=multiset_delta.compare(projected,after,keys)
    return {"schema":"pocket-lattice-e04-v1","selected_version":spec["selected_version"],
            "l20_sha256":L20_SHA256,"reviewed_component_sha256":dict(PINS),
            "input_sha256":{"crosswalk":_sha(spec),"before":_sha(before),"after":_sha(after),"request":_sha(request)},
            "projected_before_sha256":_sha(projected),"category_field":field,
            "counts":{"before_source":_counts(before,field,spec["source_vocab"]),
                      "projected_before_target":_counts(projected,field,spec["target_vocab"]),
                      "after_target":_counts(after,field,spec["target_vocab"])},
            "stages":[_stage("L08-crosswalk",gate),_stage("L07-projected-before",projected_fk),
                      _stage("L07-after",after_fk),_stage("L02-delta",delta)],"delta":delta}
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _int(raw):
    if len(raw)>17:raise ValueError("unsafe_integer")
    return int(raw)
def _float(raw):
    if len(raw)>128:raise ValueError("number_too_long")
    f=float(raw)
    if not math.isfinite(f):raise ValueError("nonfinite")
    return f
def _constant(_):raise ValueError("nonfinite")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_int,parse_float=_float,parse_constant=_constant)
        result=reconcile(request)
    except (UnicodeError,json.JSONDecodeError,RecursionError):result={"error":"invalid_json"};code=2
    except ValueError:result={"error":"invalid_mapping_qualified_request"};code=2
    else:code=0
    print(_canon(result).decode("ascii"));return code
if __name__=="__main__":raise SystemExit(main())

