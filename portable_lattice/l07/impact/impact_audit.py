"""L07-B — compare parent snapshot impact on the identical ordered child list."""
from pathlib import Path
import hashlib,json,math,sys
PIN="38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"
PARENT_ZIP_SHA256="f6b87f346d8482eaaa8acbf97a0960510048e8f419d2b919647eeefcaf99d14f"
if hashlib.sha256((Path(__file__).resolve().parents[1]/"foreign_key_audit.py").read_bytes()).hexdigest()!=PIN:
    raise ValueError("reviewed_dependency_mismatch")
from portable_lattice.l07 import foreign_key_audit
MAX_ROWS=10000
MAX_INPUT_BYTES=4*1024*1024
STATES=("valid","ambiguous","orphan","absent","null")

def _keys(v,k):
    if type(v) is not dict or set(v)!=k:raise ValueError("invalid_schema")
def _canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()
def _text(v,n):
    if type(v) is not str or len(v)>n or any(0xD800<=ord(c)<=0xDFFF for c in v):raise ValueError("invalid_text")
def _scalar(v):
    if v is None or type(v) is bool:return
    if type(v) is int and abs(v)<=(1<<53)-1:return
    if type(v) is float and math.isfinite(v):return
    if type(v) is str:_text(v,4096);return
    raise ValueError("invalid_scalar")
def _bounded(rows,budget):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError("invalid_rows")
    for row in rows:
        if type(row) is not dict or len(row)>64:raise ValueError("invalid_row")
        for k,v in row.items():_text(k,256);_scalar(v)
        budget-=len(_canon(row))+1
        if budget<0:raise ValueError("input_too_large")
    return budget
def audit(spec:dict)->dict:
    _keys(spec,{"parents_before","parents_after","children","parent_keys","child_keys"})
    before,after,children=spec["parents_before"],spec["parents_after"],spec["children"]
    pk,ck=spec["parent_keys"],spec["child_keys"]
    for keylist in (pk,ck):
        if type(keylist) is not list or not 1<=len(keylist)<=16:raise ValueError("invalid_keys")
        for k in keylist:_text(k,256)
    _bounded(children,_bounded(after,_bounded(before,MAX_INPUT_BYTES)))
    if len(_canon(spec))>MAX_INPUT_BYTES:raise ValueError("input_too_large")
    b=foreign_key_audit.audit(before,children,pk,ck)
    a=foreign_key_audit.audit(after,children,pk,ck)
    indices={x:{y:[] for y in STATES} for x in STATES}
    changed=[]
    for i,(old,new) in enumerate(zip(b["children"],a["children"])):
        if old["index"]!=i or new["index"]!=i:raise ValueError("inconsistent_parent_receipt")
        x,y=old["status"],new["status"]
        indices[x][y].append(i)
        if x!=y:changed.append(i)
    matrix={x:{y:len(ids) for y,ids in cols.items()} for x,cols in indices.items()}
    for state in STATES:
        if sum(matrix[state].values())!=b["counts"]["children"][state] or sum(matrix[x][state] for x in STATES)!=a["counts"]["children"][state]:
            raise ValueError("transition_conservation_failure")
    if sum(sum(row.values()) for row in matrix.values())!=len(children):
        raise ValueError("transition_conservation_failure")
    return {"schema":"pocket-lattice-l07-impact-v1","reviewed_parent_sha256":PIN,"parent_zip_sha256":PARENT_ZIP_SHA256,
            "input_sha256":{k:_sha(spec[k]) for k in sorted(spec)},"before":{"sha256":_sha(b),"receipt":b},
            "after":{"sha256":_sha(a),"receipt":a},"matrix":matrix,"indices":indices,"changed_indices":changed,
            "counts":{"children":len(children),"changed":len(changed),"unchanged":len(children)-len(changed)}}
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _int(s):
    if len(s)>17:raise ValueError("integer_too_large")
    return int(s)
def _float(s):
    if len(s)>128:raise ValueError("number_too_long")
    f=float(s)
    if not math.isfinite(f):raise ValueError("nonfinite")
    return f
def _constant(_):raise ValueError("nonfinite")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        r=audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_int,parse_float=_float,parse_constant=_constant))
    except (UnicodeError,RecursionError,json.JSONDecodeError):r={"error":"invalid_json"};status=2
    except ValueError:r={"error":"invalid_impact_request"};status=2
    else:status=0
    print(_canon(r).decode("ascii"));return status
if __name__=="__main__":raise SystemExit(main())

