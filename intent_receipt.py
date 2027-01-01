"""Snapshot-bound advisory search replay. Not authentication or dispatch.

Receipts bind caller-supplied descriptors, exact query bytes, explicit search
options and typed outcome. Reprepare from independently supplied descriptors
on replay. No actual registry, authority or external effects.
"""
import hashlib
import json
import intent_retrieval as intent
import intent_prefix as prefix

SCHEMA="pocket.intent-review/1"
SCOPE="synthetic_advisory_replay_only"
FIELDS={"schema","scope","snapshot_sha256","query_sha256","k","prefix_review",
        "result_sha256","result","invocation_authorized","source_authenticity_verified"}

def _digest(data):
    return hashlib.sha256(data).hexdigest()

def _hash(value):
    return type(value) is str and len(value)==64 and all(c in "0123456789abcdef" for c in value)

def _same(actual,expected):
    # Walk only the bounded expected shape. No unbounded serialization or
    # equality coercion on the untrusted receipt.
    if type(actual) is not type(expected):return False
    if type(expected) is dict:
        return len(actual)==len(expected) and all(type(k) is str and k in expected for k in actual) and all(_same(actual[k],v) for k,v in expected.items())
    if type(expected) is list:
        return len(actual)==len(expected) and all(_same(a,b) for a,b in zip(actual,expected))
    return actual==expected

def _validate_query(query,k,prefix_review):
    if type(prefix_review) is not bool or type(query) is not str:
        raise ValueError("explicit search mode and scalar query required")
    intent._query(query,k)

def capture(query,descriptors,*,k=10,prefix_review=False):
    # Validate before preparing to preserve a bounded query budget.
    _validate_query(query,k,prefix_review)
    index=prefix.prepare_prefix(descriptors) if prefix_review else intent.prepare(descriptors)
    return _capture_from_index(index,query,k,prefix_review)

def _capture_from_index(index,query,k,prefix_review):
    result=index.rank(query,k=k)
    result_digest=_digest(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8"))
    return {"schema":SCHEMA,"scope":SCOPE,"snapshot_sha256":index.snapshot_sha256,
            "query_sha256":_digest(query.encode("utf-8")),"k":k,"prefix_review":prefix_review,
            "result_sha256":result_digest,"result":result,"invocation_authorized":False,
            "source_authenticity_verified":False}

def _verdict(status,reason):
    return {"status":status,"reason":reason,"scope":SCOPE,
            "invocation_authorized":False,"source_authenticity_verified":False}

def verify(receipt,query,descriptors,*,k=10,prefix_review=False):
    return _verify(receipt,query,k,prefix_review,lambda: capture(query,descriptors,k=k,prefix_review=prefix_review))

def _verify(receipt,query,k,prefix_review,expected_receipt):
    if (type(receipt) is not dict or len(receipt)!=len(FIELDS)
        or any(type(key) is not str or key not in FIELDS for key in receipt)
        or type(receipt["schema"]) is not str or receipt["schema"]!=SCHEMA
        or type(receipt["scope"]) is not str or receipt["scope"]!=SCOPE
        or receipt["invocation_authorized"] is not False
        or receipt["source_authenticity_verified"] is not False
        or type(receipt["k"]) is not int or not 1<=receipt["k"]<=100
        or type(receipt["prefix_review"]) is not bool
        or not all(_hash(receipt[key]) for key in ("snapshot_sha256","query_sha256","result_sha256"))):
        return _verdict("REFUSED","INVALID_RECEIPT")
    try:
        expected=expected_receipt()
    except (ValueError,TypeError,UnicodeError):
        return _verdict("REFUSED","INVALID_REPLAY_INPUT")
    if receipt["snapshot_sha256"]!=expected["snapshot_sha256"]:
        return _verdict("REFUSED","SNAPSHOT_CHANGED")
    if receipt["query_sha256"]!=expected["query_sha256"]:
        return _verdict("REFUSED","QUERY_CHANGED")
    if receipt["k"]!=k or receipt["prefix_review"] is not prefix_review:
        return _verdict("REFUSED","OPTIONS_CHANGED")
    if receipt["result_sha256"]!=expected["result_sha256"] or not _same(receipt["result"],expected["result"]):
        return _verdict("REFUSED","RESULT_MISMATCH")
    return _verdict("REPLAY_MATCHED",None)


MAX_BATCH=64
BATCH_FIELDS={"receipt","query","k","prefix_review"}

def verify_many(items,descriptors):
    """Replay up to 64 receipts against one freshly prepared snapshot.

    Ordered per-item verdicts and singleton rule precedence are retained.
    Invalid receipts/queries cannot cause preparation. No persistent cache;
    caller must not concurrently mutate descriptor inputs during preparation.
    """
    if type(items) not in (list,tuple) or len(items)>MAX_BATCH:
        raise ValueError("bounded replay batch required")
    index=prefix_index=None
    bad_snapshot=False
    def expected(query,k,mode):
        nonlocal index,prefix_index,bad_snapshot
        _validate_query(query,k,mode)
        if bad_snapshot:raise ValueError("invalid snapshot")
        if index is None:
            try:index=intent.prepare(descriptors)
            except (ValueError,TypeError,UnicodeError):
                bad_snapshot=True
                raise
        if mode and prefix_index is None:
            prefix_index=prefix.PreparedPrefixDiscovery(index,tuple(sorted(index._postings)))
        return _capture_from_index(prefix_index if mode else index,query,k,mode)
    out=[]
    for item in items:
        if (type(item) is not dict or len(item)!=len(BATCH_FIELDS)
                or any(type(key) is not str or key not in BATCH_FIELDS for key in item)):
            out.append(_verdict("REFUSED","INVALID_BATCH_ITEM"))
            continue
        query,k,mode=item["query"],item["k"],item["prefix_review"]
        out.append(_verify(item["receipt"],query,k,mode,lambda:expected(query,k,mode)))
    return out
