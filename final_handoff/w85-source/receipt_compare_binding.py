"""Exact supplied valid-label context replay; no authentication or independence claim."""
import hashlib,json
import receipt_compare as cmp
SCOPE="synthetic_comparison_replay_only"
def sha(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf8")).hexdigest()
def same(a,b):
    if type(a) is not type(b):return False
    if type(b) is dict:return len(a)==len(b) and all(type(k) is str and k in b for k in a) and all(same(a[k],v) for k,v in b.items())
    if type(b) is list:return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
def _context_hash(baseline,rows,artifact_mode):
    if not cmp.valid(baseline) or type(rows) is not list or len(rows)>cmp.MAX_RECEIPTS or not all(cmp.valid(r) for r in rows):
        raise ValueError("only bounded valid receipt labels can bind exact input")
    if type(artifact_mode) is not str or artifact_mode not in ("exact","semantic","none") or ((artifact_mode=="none") != (baseline["artifact_sha256"] is None)):
        raise ValueError("invalid artifact scope")
    return sha({"baseline":baseline,"rows":rows,"artifact_mode":artifact_mode})

def _snapshot_context(baseline,rows,artifact_mode):
    # Valid receipt fields are primitive JSON labels only. Copy ordinary
    # maps so the comparator consumes the same bounded values as the input
    # digest. This is not synchronized concurrent access.
    if not cmp.valid(baseline) or type(rows) is not list or len(rows)>cmp.MAX_RECEIPTS or not all(cmp.valid(r) for r in rows):
        raise ValueError("only bounded valid receipt labels can bind exact input")
    ref=dict(baseline);items=[dict(r) for r in rows]
    context=_context_hash(ref,items,artifact_mode)
    if not same(baseline,ref) or not same(rows,items):
        raise ValueError("comparison context changed during copy")
    return ref,items,context

def capture(baseline,rows,*,artifact_mode):
    ref,items,context=_snapshot_context(baseline,rows,artifact_mode)
    return _capture_checked(ref,items,artifact_mode,context,baseline,rows)

def _capture_checked(ref,items,artifact_mode,context,baseline,rows):
    result=cmp.compare(ref,items,artifact_mode=artifact_mode)
    # A changed copy or changed original cannot publish older evidence.
    if not same(baseline,ref) or not same(rows,items) or _context_hash(ref,items,artifact_mode)!=context:
        raise ValueError("comparison input changed during computation")
    return {"schema":"pocket.synthetic-evidence-comparison/1","scope":SCOPE,
            "context_sha256":context,
            "result_sha256":sha(result),"result":result,"source_authenticity_verified":False,
            "independent_executions_verified":None,"execution_authorized":False,"invocation_authorized":False}
def verify(receipt,baseline,rows,*,artifact_mode):
    out={"scope":SCOPE,"status":"REFUSED","reason":"INVALID_CONTEXT","source_authenticity_verified":False,
         "independent_executions_verified":None,"execution_authorized":False,"invocation_authorized":False}
    fields={"schema","scope","context_sha256","result_sha256","result",
            "source_authenticity_verified","independent_executions_verified",
            "execution_authorized","invocation_authorized"}
    if (type(receipt) is not dict or len(receipt)!=len(fields)
        or any(type(k) is not str or k not in fields for k in receipt)
        or type(receipt["schema"]) is not str or receipt["schema"]!="pocket.synthetic-evidence-comparison/1"
        or type(receipt["scope"]) is not str or receipt["scope"]!=SCOPE
        or receipt["source_authenticity_verified"] is not False
        or receipt["independent_executions_verified"] is not None
        or receipt["execution_authorized"] is not False or receipt["invocation_authorized"] is not False
        or not all(cmp.match(cmp.HASH,receipt[key]) for key in ("context_sha256","result_sha256"))
        or type(receipt["result"]) is not dict):
        out["reason"]="INVALID_RECEIPT";return out
    try:ref,items,context=_snapshot_context(baseline,rows,artifact_mode)
    except (ValueError,TypeError,KeyError,OverflowError):return out
    if receipt["context_sha256"]!=context:
        out["reason"]="CONTEXT_CHANGED";return out
    try:expected=_capture_checked(ref,items,artifact_mode,context,baseline,rows)
    except (ValueError,TypeError,KeyError,OverflowError):return out
    if not same(receipt,expected):out["reason"]="RESULT_MISMATCH";return out
    out.update(status="REPLAY_MATCHED",reason=None);return out
