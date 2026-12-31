"""Fixed before/after impact of exact declared typed child-to-terminal paths."""
from collections import Counter
import hashlib,json,sys,types
from pathlib import Path

PINS=(
 ("foreign_key_audit.py",5004,"38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17"),
 ("typed-chain/typed_chain.py",5222,"5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9"),
)
def _reviewed():
    root=Path(__file__).resolve().parent.parent;saved=[]
    # Require exact full closure before activation of the reviewed A entrypoint.
    for name,n,digest in PINS:
        p=root/name
        try:
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise ValueError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=digest:raise ValueError("DEPENDENCY_MISMATCH")
        saved.append((p,b))
    # A itself rechecks the fixed sibling FK bytes and compiles the same held
    # exact reviewed source (no import search or cache) before its own audit.
    path,source=saved[1]
    mod=types.ModuleType("_l07_reviewed_typed_chain");mod.__file__=str(path)
    exec(compile(source,str(path),"exec",dont_inherit=True),mod.__dict__)
    return mod
try:chain=_reviewed()
except ValueError:
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
fk=chain.fk
MAX_BYTES=1_048_576
MAX_OUTPUT=4*1024*1024
MAX_ROWS=256
MAX_PAIR_UPPER=524288
FIELDS={"children","child_identity_keys","terminal_identity_keys","child_keys","bridge_keys","bridge_parent_keys","parent_keys","before","after"}

def _check(x):
    if not x:raise ValueError("invalid chain impact request")
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()
def _key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return "valid",tuple(fk._typed(row[k]) for k in fields)
def _row_key(row):return tuple((k,fk._typed(v)) for k,v in sorted(row.items()))

def audit(req):
    _check(type(req) is dict and req.keys()==FIELDS)
    c=req["children"];_check(type(c) is list and len(c)<=MAX_ROWS)
    child_identity=fk._keys(req["child_identity_keys"])
    terminal_identity=fk._keys(req["terminal_identity_keys"])
    shared={k:req[k] for k in ("child_keys","bridge_keys","bridge_parent_keys","parent_keys")}
    evaluated=[];tables=[];work=0
    for w in ("before","after"):
        snap=req[w];_check(type(snap) is dict and snap.keys()=={"bridges","parents"})
        b,p=snap["bridges"],snap["parents"]
        _check(type(b) is list and type(p) is list and len(b)<=MAX_ROWS and len(p)<=MAX_ROWS)
        work+=len(c)*len(b)+len(b)**2+len(b)*len(p)+len(p)**2
        _check(work<=MAX_PAIR_UPPER)
        result=chain.audit(dict(children=c,bridges=b,parents=p,**shared))
        evaluated.append(result);tables.append(p)
    child_ids=[];seen=set()
    for r in c:
        status,key=_key(r,child_identity)
        _check(status=="valid" and key not in seen);seen.add(key);child_ids.append(_sha(key))
    if len(set(child_ids))!=len(child_ids):raise RuntimeError("child identity digest collision")
    identities=[];identity_counts=[]
    for rows in tables:
        keys=[_key(r,terminal_identity) for r in rows]
        identities.append(keys);identity_counts.append(Counter(key for status,key in keys if status=="valid"))
    def describe(w,i):
        t=evaluated[w]["child_traces"][i]
        ti=t["terminal_parent_index"];status="unavailable";key=None;rowkey=None
        if ti is not None:
            status,k=identities[w][ti]
            if status=="valid":
                if identity_counts[w][k]!=1:status="ambiguous"
                else:key=k
            rowkey=_row_key(tables[w][ti])
        return dict(bridge_status=t["bridge_status"],bridge_index=t["bridge_index"],
                    terminal_status=t["terminal_status"],terminal_parent_index=ti,
                    terminal_identity_status=status,terminal_identity_sha256=_sha(key) if key is not None else None,
                    reached_terminal_row_sha256=_sha(rowkey) if rowkey is not None else None),key,rowkey
    result=[];transitions=Counter();identity_changes=Counter();row_changes=Counter()
    for i,cid in enumerate(child_ids):
        a,ak,ar=describe(0,i);b,bk,br=describe(1,i)
        idchange="unavailable" if ak is None or bk is None else "same" if ak==bk else "changed"
        rowchange="unavailable" if ar is None or br is None else "same" if ar==br else "changed"
        moved=None if ar is None or br is None else a["terminal_parent_index"]!=b["terminal_parent_index"]
        transitions[(a["bridge_status"],a["terminal_status"],b["bridge_status"],b["terminal_status"])]+=1
        identity_changes[idchange]+=1;row_changes[rowchange]+=1
        result.append(dict(child_index=i,child_identity_sha256=cid,before=a,after=b,
                           terminal_identity_change=idchange,reached_terminal_row_content_change=rowchange,
                           terminal_index_moved=moved))
    if not(sum(transitions.values())==sum(identity_changes.values())==sum(row_changes.values())==len(c)):
        raise RuntimeError("transition conservation")
    return dict(schema="pocket.lattice.l07.chain_impact.v1",
        scope="same supplied uniquely identified child rows; declared two-hop typed reachability and terminal identity only",
        child_identity_key_count=len(child_identity),terminal_identity_key_count=len(terminal_identity),
        children=result,child_count=len(c),
        transitions=[dict(before_bridge_status=a,before_terminal_status=b,after_bridge_status=c,after_terminal_status=d,count=n)
                     for (a,b,c,d),n in sorted(transitions.items())],
        terminal_identity_change_counts={k:identity_changes[k] for k in ("same","changed","unavailable")},
        reached_terminal_row_content_change_counts={k:row_changes[k] for k in ("same","changed","unavailable")},
        before_chain_receipt_sha256=_sha(evaluated[0]),after_chain_receipt_sha256=_sha(evaluated[1]),
        before_chain_counts=evaluated[0]["counts"],after_chain_counts=evaluated[1]["counts"],
        input_sha256=_sha(req),work=dict(nested_pair_upper_bound=work,nested_pair_limit=MAX_PAIR_UPPER),
        actual_join_performed=False,actual_mutation_performed=False,actual_cascade_performed=False,
        identity_inferred=False,external_source_verified=False)

def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    return audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=fk._object,parse_int=fk._int,parse_float=fk._float,parse_constant=fk._constant))
def main():
    try:
        out=_canon(run(sys.stdin.buffer.read(MAX_BYTES+1)));_check(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
