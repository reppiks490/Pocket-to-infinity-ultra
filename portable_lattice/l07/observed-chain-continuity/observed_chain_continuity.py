"""Fixed actual observed typed chain comparison across two supplied snapshots."""
import hashlib,json,math,struct,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path

PIN={
    "foreign_key_audit.py":(5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"),
    "typed-chain/typed_chain.py":(5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
}
ROOT=Path(__file__).resolve().parent.parent
FIELDS=("child_keys","bridge_keys","bridge_parent_keys","parent_keys","child_identity_keys","bridge_identity_keys","terminal_identity_keys")
TABLES=("children","bridges","parents")
AXES=("bridge_before","bridge_after","terminal_before","terminal_after","child_fk","bridge_identity","bridge_outbound_fk","terminal_identity")
STATES=("valid","ambiguous","orphan","absent","null")
MAX_RAW=1048576
def fail():raise ValueError("INVALID_INPUT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(b):return hashlib.sha256(b).hexdigest()
def obj(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def integer(s):
    if len(s)>17:fail()
    return int(s)
def floating(s):
    v=float(s)
    if not math.isfinite(v):fail()
    return v
def load(raw):
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=obj,parse_int=integer,parse_float=floating,parse_constant=lambda _:fail())
def keys(x):
    if type(x) is not list or not 1<=len(x)<=16:fail()
    if any(type(k) is not str or not k.strip() or len(k)>256 or any(0xD800<=ord(c)<=0xDFFF for c in k) for k in x) or len(set(x))!=len(x):fail()
def typed(v):
    # Binary64 sign and type tags; integer and boolean do not collide.
    return (type(v).__name__,struct.pack(">d",v) if type(v) is float else v)
def key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return "valid",tuple(typed(row[k]) for k in fields)
def lookup(row,fields,rows,other):
    st,k=key(row,fields)
    if st!="valid":return st,None
    found=[i for i,x in enumerate(rows) if key(x,other)==("valid",k)]
    return ("valid",found[0]) if len(found)==1 else ("ambiguous" if found else "orphan",None)
def identity(row,fields,rows):
    if row is None:return "unreached",None
    st,k=key(row,fields)
    if st!="valid":return st,None
    if sum(key(x,fields)==("valid",k) for x in rows)!=1:return "ambiguous",None
    return "valid",k
def compare(a,b):
    if a[0]!= "valid" or b[0]!="valid":return "unavailable"
    return "same" if a[1]==b[1] else "changed"
def validate(r):
    if type(r) is not dict or set(r)!=set(FIELDS)|{"before","after"}:fail()
    for f in FIELDS:keys(r[f])
    if len(r["child_keys"])!=len(r["bridge_keys"]) or len(r["bridge_parent_keys"])!=len(r["parent_keys"]):fail()
    for side in ("before","after"):
        s=r[side]
        if type(s) is not dict or set(s)!=set(TABLES):fail()
        if any(type(s[t]) is not list or len(s[t])>256 for t in TABLES):fail()
def receipts(r):
    # Read only these two literal files, then stage the same checked bytes into
    # a private disposable tree. Neither input nor output selects a source path.
    pinned={}
    for name,(length,sha) in PIN.items():
        with (ROOT/name).open("rb") as f:b=f.read(length+1)
        if len(b)!=length or digest(b)!=sha:raise ValueError("DEPENDENCY_MISMATCH")
        pinned[name]=b
    out={}
    with tempfile.TemporaryDirectory(prefix="l07-reviewed-") as private:
        p=Path(private)
        for name,b in pinned.items():
            dest=p/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        for side in ("before","after"):
            a={**r[side],**{k:r[k] for k in FIELDS[:4]}}
            raw=canon(a)
            if len(raw)>524288:fail() # exactly the original A CLI cap
            result=subprocess.run([sys.executable,"-I","-B",str(p/"typed-chain/typed_chain.py")],input=raw,capture_output=True,timeout=30,env={"PATH":"/usr/bin:/bin","PYTHONDONTWRITEBYTECODE":"1"})
            if result.returncode or len(result.stdout)>4194304 or result.stderr:fail()
            report=load(result.stdout)
            if result.stdout!=canon(report)+b"\n" or report["input_sha256"]!=digest(raw) or report["reviewed_fk_sha256"]!=PIN["foreign_key_audit.py"][1]:fail()
            out[side]=(report,digest(result.stdout),digest(raw))
    return out
def side_rows(r,side,report):
    s=r[side];children,bridges,parents=(s[t] for t in TABLES)
    traces=report["child_traces"]
    if len(traces)!=len(children):fail()
    rows={};statuses=Counter();availability={label:Counter() for label in AXES[4:]}
    for i,c in enumerate(children):
        ci=key(c,r["child_identity_keys"])
        if ci[0]!="valid" or ci[1] in rows:fail()
        bs,j=lookup(c,r["child_keys"],bridges,r["bridge_keys"])
        b=bridges[j] if j is not None else None
        ts,k=lookup(b,r["bridge_parent_keys"],parents,r["parent_keys"]) if b is not None else ("blocked_upstream",None)
        p=parents[k] if k is not None else None
        if traces[i]!={"child_index":i,"bridge_status":bs,"bridge_index":j,"terminal_status":ts,"terminal_parent_index":k}:fail()
        sig=(bs,ts,key(c,r["child_keys"]),identity(b,r["bridge_identity_keys"],bridges),
             key(b,r["bridge_parent_keys"]) if b is not None else ("unreached",None),identity(p,r["terminal_identity_keys"],parents))
        rows[ci[1]]=sig;statuses[(bs,ts)]+=1
        for label,val in zip(AXES[4:],sig[2:]):availability[label][val[0]]+=1
    if report["counts"]!={"total_children":len(children),"terminal_resolved":sum(v for (b,t),v in statuses.items() if t=="valid"),"terminal_unresolved":sum(v for (b,t),v in statuses.items() if t!="valid"),"terminal_status":{t:sum(v for (b,tt),v in statuses.items() if tt==t) for t in (*STATES,"blocked_upstream")}}:fail()
    return rows,{"chain_status":[{"states":list(k),"count":v} for k,v in sorted(statuses.items())],"availability":{k:dict(sorted(v.items())) for k,v in availability.items()}}
def audit(r):
    validate(r)
    exact=receipts(r)
    a,ac=side_rows(r,"before",exact["before"][0]);b,bc=side_rows(r,"after",exact["after"][0])
    shared=a.keys()&b.keys();removed=a.keys()-b.keys();added=b.keys()-a.keys()
    joint=Counter((a[k][0],b[k][0],a[k][1],b[k][1],*(compare(a[k][i],b[k][i]) for i in range(2,6))) for k in shared)
    if sum(joint.values())!=len(shared) or len(shared)+len(removed)!=len(a) or len(shared)+len(added)!=len(b):fail()
    return {"schema":"pocket.lattice.l07.observed_chain_continuity.v1","request_sha256":digest(canon(r)),
            "scope":"Two supplied actual lookup snapshots under caller-declared typed child identity; no inferred identity, physical persistence, causal attribution, join, mutation or external verification.",
            "source_pins":{name:sha for name,(_,sha) in PIN.items()},"axes":list(AXES),
            "roster":{"before":len(a),"after":len(b),"shared":len(shared),"removed":len(removed),"added":len(added),"union":len(a.keys()|b.keys())},
            "side_receipts":{side:{"a_stdout_sha256":exact[side][1],"a_input_sha256":exact[side][2],**summary} for side,summary in (("before",ac),("after",bc))},
            "shared_joint":[{"states":list(k),"count":v} for k,v in sorted(joint.items())]}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_RAW+1)
        if len(raw)>MAX_RAW:fail()
        report=canon(audit(load(raw)))+b"\n"
        if len(report)>MAX_RAW:fail()
        sys.stdout.buffer.write(report);return 0
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        print('{"error":"INVALID_INPUT_OR_PIN"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
