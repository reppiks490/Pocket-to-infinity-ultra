"""Bind exact query bytes and recomputed synthetic review result, not authority."""
import hashlib,json
import intent_retrieval as intent
import review_workflow as work
SCOPE="synthetic_query_bound_review_replay_only"
def sha(data):return hashlib.sha256(data).hexdigest()
def same(a,b):
    if type(a) is not type(b):return False
    if type(b) is dict:
        return len(a)==len(b) and all(type(k) is str and k in b for k in a) and all(same(a[k],v) for k,v in b.items())
    if type(b) is list:return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
MAX_CONTEXT_BYTES=8*1024*1024
MAX_CONTEXT_NODES=250000
def context_hash(inputs):
    # Serialize bounded ordinary fixture shape only. Raw str vs bytes is an
    # explicit part of input identity, independent of the plan's wire digest.
    raw=inputs.get("raw")
    if type(raw) not in (str,bytes) or len(raw)>65536:raise ValueError("bounded raw wire required")
    if type(raw) is str:
        try:data=raw.encode("utf-8")
        except UnicodeError:raise ValueError("invalid raw scalar") from None
    else:data=raw
    if len(data)>65536:raise ValueError("raw wire budget")
    candidate=dict(inputs,raw={"type":"text" if type(raw) is str else "bytes","hex":data.hex()})
    nodes=0;size=0;pending=[(candidate,0)]
    while pending:
        obj,depth=pending.pop();nodes+=1
        if depth>16 or nodes>MAX_CONTEXT_NODES:raise ValueError("context node budget")
        if type(obj) is dict:
            if nodes+len(pending)+2*len(obj)>MAX_CONTEXT_NODES:raise ValueError("context node budget")
            for key,value in obj.items():
                if type(key) is not str:raise ValueError("ordinary context key")
                pending.append((key,depth+1));pending.append((value,depth+1))
        elif type(obj) is list:
            if nodes+len(pending)+len(obj)>MAX_CONTEXT_NODES:raise ValueError("context node budget")
            pending.extend((v,depth+1) for v in obj)
        elif type(obj) is str:
            if len(obj)>131072:raise ValueError("context text bound")
            try:size+=len(obj.encode("utf8"))
            except UnicodeError:raise ValueError("invalid context scalar") from None
            if size>MAX_CONTEXT_BYTES:raise ValueError("context byte budget")
        elif type(obj) is int:
            if abs(obj)>10**18:raise ValueError("context integer bound")
        elif type(obj) not in (bool,type(None)):raise ValueError("ordinary bounded context required")
    digest=hashlib.sha256();total=0
    for part in json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).iterencode(candidate):
        chunk=part.encode("utf8");total+=len(chunk)
        if total>MAX_CONTEXT_BYTES:raise ValueError("context encoded byte budget")
        digest.update(chunk)
    return digest.hexdigest()

def capture(**inputs):
    q=inputs.get("query")
    if type(q) is not str:raise ValueError("ordinary query required")
    intent._query(q,10)
    context_sha256=context_hash(inputs)
    result=work.review(**inputs)
    return {"schema":"pocket.synthetic-query-review/2","scope":SCOPE,"query_sha256":sha(q.encode("utf-8")),
            "context_sha256":context_sha256,
            "result_sha256":sha(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")),
            "result":result,"source_authenticity_verified":False,"execution_authorized":False,"invocation_authorized":False}
def valid_envelope(receipt):
    fields={"schema","scope","query_sha256","context_sha256","result_sha256","result",
            "source_authenticity_verified","execution_authorized","invocation_authorized"}
    def digest(value):
        return type(value) is str and len(value)==64 and all(c in "0123456789abcdef" for c in value)
    return (type(receipt) is dict and len(receipt)==len(fields) and
            all(type(k) is str and k in fields for k in receipt) and
            type(receipt["schema"]) is str and receipt["schema"]=="pocket.synthetic-query-review/2" and
            type(receipt["scope"]) is str and receipt["scope"]==SCOPE and
            all(receipt[k] is False for k in ("source_authenticity_verified","execution_authorized","invocation_authorized")) and
            all(digest(receipt[k]) for k in ("query_sha256","context_sha256","result_sha256")) and
            type(receipt["result"]) is dict)

def verify(receipt,**inputs):
    out={"scope":SCOPE,"status":"REFUSED","reason":"INVALID_REPLAY_INPUT","replayed_status":None,
         "source_authenticity_verified":False,"execution_authorized":False,"invocation_authorized":False}
    if not valid_envelope(receipt):out["reason"]="INVALID_RECEIPT";return out
    try:expected=capture(**inputs)
    except (ValueError,TypeError,KeyError,UnicodeError):return out
    if type(receipt["query_sha256"]) is not str or receipt["query_sha256"]!=expected["query_sha256"]:
        out["reason"]="QUERY_CHANGED";return out
    if type(receipt["context_sha256"]) is not str or receipt["context_sha256"]!=expected["context_sha256"]:
        out["reason"]="CONTEXT_CHANGED";return out
    if not same(receipt,expected):
        out["reason"]="REVIEW_RESULT_MISMATCH";return out
    out.update(status="REPLAY_MATCHED",reason=None,replayed_status=expected["result"]["status"])
    return out

def summary(receipt,**inputs):
    """Fixed summary of recomputed shape; hide stale or forged candidate fields."""
    if valid_envelope(receipt):
        try:expected=capture(**inputs)
        except (ValueError,TypeError,KeyError,UnicodeError):expected=None
    else:expected=None
    if expected is None or not same(receipt,expected):
        return "Exact review replay: REFUSED\nCandidate ID (advisory): none\nPlan: none\nExecution authorization: NO"
    result=expected["result"]
    selected=result["selected_id"]
    candidate=str(selected) if type(selected) is int and result["status"]=="PLAN_ONLY" else "none"
    return "\n".join(["Exact review replay: MATCHED","Review state: "+result["status"],
        "Candidate ID (advisory): "+candidate,
        "Plan: "+("recomputed plan-only shape" if result["status"]=="PLAN_ONLY" else "none"),
        "Source authenticity: UNKNOWN","Execution authorization: NO"])
