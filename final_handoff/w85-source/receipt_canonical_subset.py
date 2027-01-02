"""Explicit, offline restricted cross-language digest consistency check.

This module never infers the canonicalization profile from receipt labels.
Matching bytes are not source authentication, execution proof, or authority.
Floats and large integers remain unverified rather than rounded or coerced.
"""
import hashlib,json,re,math

PROFILE='pocket-engine-canonical-safe-integer-v1'
DIGEST=re.compile(r'[0-9a-f]{64}\Z')
MAX_BYTES=1024*1024
MAX_NODES=50_000
MAX_DEPTH=40
MAX_SAFE=2**53-1

class UnsupportedNumber(ValueError):pass

def canonical_digest(value):
    h=hashlib.sha256();remaining=MAX_BYTES;nodes=0
    def emit(text):
        nonlocal remaining
        raw=text.encode('utf-8',errors='strict')
        remaining-=len(raw)
        if remaining<0:raise ValueError('canonical byte budget')
        h.update(raw)
    def charge():
        nonlocal nodes
        nodes+=1
        if nodes>MAX_NODES:raise ValueError('canonical node budget')
    def string(value):
        if len(value)>remaining:raise ValueError('string byte budget')
        emit(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')))
    def visit(x,depth):
        charge()
        if depth>MAX_DEPTH:raise ValueError('canonical depth budget')
        t=type(x)
        if t is type(None):emit('null')
        elif t is bool:emit('true' if x else 'false')
        elif t is int:
            if not -MAX_SAFE<=x<=MAX_SAFE:raise UnsupportedNumber('unsafe integer')
            emit(str(x))
        elif t is float:
            if not math.isfinite(x):raise ValueError('nonfinite number')
            raise UnsupportedNumber('floating canonical form not supported')
        elif t is str:string(x)
        elif t is list:
            if len(x)>MAX_NODES-nodes:raise ValueError('node budget')
            emit('[')
            for i,v in enumerate(x):
                if i:emit(',')
                visit(v,depth+1)
            emit(']')
        elif t is dict:
            if len(x)*2>MAX_NODES-nodes:raise ValueError('node budget')
            chars=0
            for k in x:
                if type(k) is not str:raise ValueError('nontext key')
                chars+=len(k)
                if chars>remaining:raise ValueError('key work budget')
            emit('{')
            # JavaScript .sort() compares UTF-16 code units, not Unicode
            # scalar order; big-endian encoded units preserve that order.
            for i,k in enumerate(sorted(x,key=lambda key:key.encode('utf-16-be',errors='strict'))):
                charge()
                if i:emit(',')
                string(k);emit(':');visit(x[k],depth+1)
            emit('}')
        else:raise ValueError('non-JSON type')
    visit(value,0)
    return h.hexdigest()

def verify(receipt,profile):
    out={'profile':PROFILE,'source_authenticated':False,'execution_authorized':False}
    if type(profile)is not str or profile!=PROFILE:return {**out,'status':'UNVERIFIED_PROFILE'}
    if (type(receipt)is not dict or type(receipt.get('status'))is not str or receipt.get('status')!='EXECUTED' or 'result' not in receipt
            or type(receipt.get('result_sha256'))is not str or DIGEST.fullmatch(receipt['result_sha256']) is None):
        return {**out,'status':'INVALID_RECEIPT'}
    try:actual=canonical_digest(receipt['result'])
    except UnsupportedNumber:return {**out,'status':'UNVERIFIED_NUMBER'}
    except (ValueError,UnicodeError,RecursionError,OverflowError):return {**out,'status':'INVALID_OR_BOUNDED_RESULT'}
    return {**out,'status':'MATCHED' if actual==receipt['result_sha256'] else 'MISMATCH','computed_sha256':actual}
