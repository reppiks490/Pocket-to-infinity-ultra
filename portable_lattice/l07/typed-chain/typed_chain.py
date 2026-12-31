"""Fixed offline child/bridge/terminal identity reachability; no payload join."""
import hashlib,json,sys,types
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent.parent
PIN="38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"
# One bounded read of the fixed sibling; compile exactly the same verified bytes.
# No import-path search, cache lookup, input-selected source, or second file read.
DEPENDENCY=ROOT/"foreign_key_audit.py"
try:
    with DEPENDENCY.open("rb") as handle:
        source=handle.read(65537)
    if len(source)>65536 or hashlib.sha256(source).hexdigest()!=PIN:raise ValueError()
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
fk=types.ModuleType("reviewed_foreign_key_audit")
fk.__file__=str(DEPENDENCY)
exec(compile(source,str(DEPENDENCY),"exec",dont_inherit=True),fk.__dict__)
del source
MAX_BYTES=524288
MAX_ROWS=256
FIELDS={"children","bridges","parents","child_keys","bridge_keys","bridge_parent_keys","parent_keys"}
STATES=("valid","ambiguous","orphan","absent","null")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
def bad():raise ValueError("INVALID_INPUT")
def typed(v):
    # Separate exact identity representation, including binary64 signed zero.
    if type(v) is float:return ("float",v.hex())
    return (type(v).__name__,v)
def key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return None,tuple(typed(row[k]) for k in fields)
def independent_lookup(row,fields,targets,targetfields):
    err,k=key(row,fields)
    if err:return err,None
    matches=[j for j,t in enumerate(targets) if key(t,targetfields)==(None,k)]
    return ("orphan",None) if not matches else ("ambiguous",None) if len(matches)>1 else ("valid",matches[0])
def verify_hop(receipt,children,child_keys,parents,parent_keys):
    if len(receipt["children"])!=len(children) or len(receipt["parents"])!=len(parents):bad()
    counts=Counter()
    for i,(child,w) in enumerate(zip(children,receipt["children"])):
        status,j=independent_lookup(child,child_keys,parents,parent_keys)
        if (w["index"],w["status"],w.get("parent_index"))!=(i,status,j):bad()
        counts[status]+=1
    if receipt["counts"]["children"]!={"input":len(children),**{s:counts[s] for s in STATES}}:bad()
    pcounts=Counter()
    for i,(parent,w) in enumerate(zip(parents,receipt["parents"])):
        error,k=key(parent,parent_keys)
        matches=[j for j,t in enumerate(parents) if key(t,parent_keys)==(None,k)] if error is None else []
        status=error or ("duplicate" if len(matches)>1 else "unique")
        if (w["index"],w["status"])!=(i,status):bad()
        pcounts[status]+=1
    if receipt["counts"]["parents"]!={"input":len(parents),**{s:pcounts[s] for s in ("unique","duplicate","absent","null")}}:bad()
def audit(req):
    if type(req) is not dict or set(req)!=FIELDS:bad()
    c,b,p=(req[f] for f in ("children","bridges","parents"))
    if any(type(x) is not list or len(x)>MAX_ROWS for x in (c,b,p)):bad()
    ck,bk,bp,pk=(req[f] for f in ("child_keys","bridge_keys","bridge_parent_keys","parent_keys"))
    # Both hops validate all flat payloads, including unreachable bridge rows.
    first=fk.audit(b,c,bk,ck)
    second=fk.audit(p,b,pk,bp)
    # Independent nested-loop identity checks, not the original hash-map internals.
    verify_hop(first,c,ck,b,bk)
    verify_hop(second,b,bp,p,pk)
    traces=[];counts=Counter()
    for i,w in enumerate(first["children"]):
        bstatus=w["status"]
        j=w.get("parent_index") if bstatus=="valid" else None
        if j is None:tstatus="blocked_upstream";idx=None
        else:
            t=second["children"][j];tstatus=t["status"];idx=t.get("parent_index") if tstatus=="valid" else None
        traces.append(dict(child_index=i,bridge_status=bstatus,bridge_index=j,terminal_status=tstatus,terminal_parent_index=idx))
        counts[tstatus]+=1
    if sum(counts.values())!=len(c):bad()
    return dict(schema="pocket.lattice.l07.typed_chain.v1",scope="Declared ordered two-hop typed identity only; no joined payload, row mutation, cascade, inferred record identity or external source verification.",input_sha256=digest(req),reviewed_fk_sha256=PIN,child_traces=traces,hop_child_bridge=first,hop_bridge_parent=second,counts=dict(total_children=len(c),terminal_resolved=counts["valid"],terminal_unresolved=len(c)-counts["valid"],terminal_status={s:counts[s] for s in (*STATES,"blocked_upstream")}))
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=fk._object,parse_int=fk._int,parse_float=fk._float,parse_constant=fk._constant)
        report=audit(req)
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(report));return 0
if __name__=="__main__":raise SystemExit(main())
