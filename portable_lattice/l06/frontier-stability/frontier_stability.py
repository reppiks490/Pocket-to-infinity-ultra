"""Exact synthetic before/after complete-case feasible-subset and frontier stability."""
import hashlib,itertools,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l06/missingness.py': {'bytes': 6459, 'git_blob': '5480f583f5a1188ffa47b9cbc346a259677da936', 'sha256': 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'}, 'portable_lattice/l06/observed-frontier/observed_frontier.py': {'bytes': 8842, 'git_blob': '8656165fdf1dadb0ec93febbdee6c7414e33d269', 'sha256': 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'}}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return sha(canon(v).encode("ascii"))
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
# Preflight both exact reviewed literal buffers before any activation.
buffers={}
try:
    for name,pin in PINS.items():
        with (ROOT/name).open("rb") as f:source=f.read(pin["bytes"]+1)
        if len(source)!=pin["bytes"] or sha(source)!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[name]=source
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l06/observed-frontier/observed_frontier.py"
up=types.ModuleType("_reviewed_l06_frontier");up.__file__=str(ROOT/path)
# Original frontier itself reads and compiles its exact sibling verified bytes.
exec(compile(buffers[path],up.__file__,"exec",dont_inherit=True),up.__dict__)
del buffers
MAX_BYTES=524288
MAX_CANDIDATES=8
MAX_STRATA=4
MAX_ROWS=256
MAX_OUTPUT=4*1024*1024
def preflight(q):
    if type(q) is not dict or set(q)!={"required_columns","candidates","strata"}:bad()
    if type(q["candidates"]) is not list or len(q["candidates"])>MAX_CANDIDATES or type(q["strata"]) is not list or not 1<=len(q["strata"])<=MAX_STRATA:bad()
    if any(type(s) is not dict or type(s.get("rows")) is not list for s in q["strata"]):bad()
    if sum(len(s["rows"]) for s in q["strata"])>MAX_ROWS:bad()
def contract(a):
    return dict(required_columns=a["required_columns"],candidates=a["candidates"],strata=[dict(stratum_id=s["stratum_id"],minimum_complete=s["minimum_complete"]) for s in a["strata"]])
def independent(spec,a):
    """Direct per-subset row scan; independent of upstream mask/zeta transform."""
    req=a["required_columns"];names=[c["column"] for c in a["candidates"]]
    costs={c["column"]:c["cost"] for c in a["candidates"]}
    groups=sorted(spec["strata"],key=lambda s:s["stratum_id"])
    entries={}
    for k in range(len(names)+1):
        for cols in itertools.combinations(names,k):
            counts=tuple(sum(all(c in row and row[c] is not None for c in req+list(cols)) for row in g["rows"]) for g in groups)
            entries[cols]=dict(optional_cost=sum(costs[c] for c in cols),complete_support=counts,feasible=all(n>=g["minimum_complete"] for n,g in zip(counts,groups)))
    F={c for c,v in entries.items() if v["feasible"]}
    def dominates(x,y,glob):
        X,Y=entries[x],entries[y]
        if not (len(x)>=len(y) if glob else len(x)==len(y)):return False
        return X["optional_cost"]<=Y["optional_cost"] and all(i>=j for i,j in zip(X["complete_support"],Y["complete_support"])) and ((glob and len(x)>len(y)) or X["optional_cost"]<Y["optional_cost"] or X["complete_support"]!=Y["complete_support"])
    per={x for x in F if not any(dominates(y,x,False) for y in F)}
    glob={x for x in F if not any(dominates(y,x,True) for y in F)}
    def compare_rows(actual,expected):
        if len(actual)!=len(expected) or {tuple(x["optional_columns"]) for x in actual}!=expected:bad("INVARIANT_FAILURE")
        for x in actual:
            e=entries[tuple(x["optional_columns"])]
            if x["optional_cost"]!=e["optional_cost"] or tuple(x["complete_support"])!=e["complete_support"]:bad("INVARIANT_FAILURE")
    if a["feasible_subset_count"]!=len(F) or a["evaluated_subset_count"]!=len(entries) or tuple(a["required_complete_support"])!=entries[()]["complete_support"]:bad("INVARIANT_FAILURE")
    if len(a["frontier_by_optional_count"])!=len(names)+1:bad("INVARIANT_FAILURE")
    for k,row in enumerate(a["frontier_by_optional_count"]):
        if row["optional_count"]!=k or row["feasible_subset_count"]!=sum(len(x)==k for x in F):bad("INVARIANT_FAILURE")
        compare_rows(row["subsets"],{x for x in per if len(x)==k})
    compare_rows(a["global_frontier"],glob)
    return entries,F,per,glob
def transition(before,after):
    sort=lambda v:[list(x) for x in sorted(v,key=lambda x:(len(x),x))]
    return dict(before_count=len(before),after_count=len(after),retained=sort(before&after),entered=sort(after-before),exited=sort(before-after))
def audit(req):
    if type(req) is not dict or set(req)!={"before","after"}:bad()
    preflight(req["before"]);preflight(req["after"])
    B=up.audit(req["before"]);A=up.audit(req["after"])
    c=contract(B)
    if c!=contract(A):bad("CONTRACT_MISMATCH")
    b,bf,bp,bg=independent(req["before"],B);a,af,ap,ag=independent(req["after"],A)
    if set(a)!=set(b):bad("INVARIANT_FAILURE")
    subsets=[]
    for k in sorted(b,key=lambda x:(len(x),x)):
        x,y=b[k],a[k]
        if x["optional_cost"]!=y["optional_cost"]:bad("INVARIANT_FAILURE")
        before,after=x["complete_support"],y["complete_support"]
        subsets.append(dict(optional_columns=list(k),optional_cost=x["optional_cost"],before_support=list(before),after_support=list(after),support_delta=[j-i for i,j in zip(before,after)],support_changed=before!=after,before_feasible=k in bf,after_feasible=k in af,before_per_cardinality_nondominated=k in bp,after_per_cardinality_nondominated=k in ap,before_global_nondominated=k in bg,after_global_nondominated=k in ag))
    per=[]
    for k in range(len(c["candidates"])+1):
        per.append(dict(optional_count=k,feasible=transition({x for x in bf if len(x)==k},{x for x in af if len(x)==k}),frontier=transition({x for x in bp if len(x)==k},{x for x in ap if len(x)==k})))
    denominators=[dict(stratum_id=x["stratum_id"],before_rows=x["row_count"],after_rows=y["row_count"],row_delta=y["row_count"]-x["row_count"]) for x,y in zip(B["strata"],A["strata"])]
    result=dict(schema="pocket.lattice.l06.frontier_stability.v1",scope="Two supplied snapshots under identical literal complete-case support/cost contract. No row identity pairing, source completeness, population inference, actual selection or imputation.",contract=c,stratum_denominators=denominators,support_vector_strata=B["support_vector_strata"],subsets=subsets,feasible=transition(bf,af),global_frontier=transition(bg,ag),per_cardinality=per,before_frontier_sha256=digest(B),after_frontier_sha256=digest(A),before_frontier=B,after_frontier=A,dependency_pins=PINS)
    if len(canon(result).encode("ascii"))>MAX_OUTPUT:bad()
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=up.missingness._object,parse_int=up.missingness._integer,parse_float=up.missingness._real,parse_constant=up.missingness._constant)
        result=audit(req)
    except Refused as e:
        print(canon({"error":str(e)}),file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError,RuntimeError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
