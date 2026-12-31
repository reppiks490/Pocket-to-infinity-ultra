"""Exact bounded caller-declared availability-completion frontier robustness."""
import copy,hashlib,itertools,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l06/missingness.py': {'bytes': 6459, 'git_blob': '5480f583f5a1188ffa47b9cbc346a259677da936', 'sha256': 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'}, 'portable_lattice/l06/observed-frontier/observed_frontier.py': {'bytes': 8842, 'git_blob': '8656165fdf1dadb0ec93febbdee6c7414e33d269', 'sha256': 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'}}
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
buffers={}
try:
    for name,pin in PINS.items():
        with (ROOT/name).open("rb") as f:source=f.read(pin["bytes"]+1)
        if len(source)!=pin["bytes"] or hashlib.sha256(source).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[name]=source
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l06/observed-frontier/observed_frontier.py"
up=types.ModuleType("_reviewed_l06_frontier");up.__file__=str(ROOT/path)
exec(compile(buffers[path],up.__file__,"exec",dont_inherit=True),up.__dict__)
del buffers
MAX_BYTES=524288
MAX_CANDIDATES=6
MAX_STRATA=4
MAX_ROWS=128
MAX_UNCERTAIN=6
MAX_SUPPORT_WORK=262144
MAX_OUTPUT=4*1024*1024
def preflight(spec):
    if type(spec) is not dict or set(spec)!={"required_columns","candidates","strata"}:bad()
    if type(spec["candidates"]) is not list or len(spec["candidates"])>MAX_CANDIDATES or type(spec["strata"]) is not list or not 1<=len(spec["strata"])<=MAX_STRATA:bad()
    if any(type(s) is not dict or type(s.get("rows")) is not list for s in spec["strata"]):bad()
    if sum(len(s["rows"]) for s in spec["strata"])>MAX_ROWS:bad()
def nominations(cells,spec,baseline):
    if type(cells) is not list or len(cells)>MAX_UNCERTAIN:bad("AVAILABILITY_GATE")
    selected=set(baseline["required_columns"])|{c["column"] for c in baseline["candidates"]}
    groups={s["stratum_id"]:s for s in spec["strata"]}
    seen=set();result=[]
    for c in cells:
        if type(c) is not dict or set(c)!={"stratum_id","row_index","column","baseline_state","allowed_states"}:bad("AVAILABILITY_GATE")
        sid,i,k=c["stratum_id"],c["row_index"],c["column"]
        if type(sid) is not str or sid not in groups or type(i) is not int or not 0<=i<len(groups[sid]["rows"]) or type(k) is not str or k not in selected:bad("AVAILABILITY_GATE")
        if (sid,i,k) in seen or c["allowed_states"]!=["unavailable","available"]:bad("AVAILABILITY_GATE")
        seen.add((sid,i,k));r=groups[sid]["rows"][i]
        state="absent" if k not in r else "null" if r[k] is None else "observed"
        if state=="observed" or c["baseline_state"]!=state:bad("AVAILABILITY_GATE")
        result.append(c)
    return sorted(result,key=lambda c:(c["stratum_id"],c["row_index"],c["column"]))
def independent(spec,baseline,cells,mask):
    active={(c["stratum_id"],c["row_index"],c["column"]) for i,c in enumerate(cells) if mask&(1<<i)}
    req=baseline["required_columns"];names=[c["column"] for c in baseline["candidates"]]
    costs={c["column"]:c["cost"] for c in baseline["candidates"]}
    groups=sorted(spec["strata"],key=lambda s:s["stratum_id"])
    entries={}
    for k in range(len(names)+1):
        for cols in itertools.combinations(names,k):
            counts=tuple(sum(all((field in row and row[field] is not None) or (g["stratum_id"],i,field) in active for field in req+list(cols)) for i,row in enumerate(g["rows"])) for g in groups)
            entries[cols]=(sum(costs[c] for c in cols),counts,all(n>=g["minimum_complete"] for n,g in zip(counts,groups)))
    F={k for k,v in entries.items() if v[2]}
    def dom(a,b,glob):
        A,B=entries[a],entries[b]
        return (len(a)>=len(b) if glob else len(a)==len(b)) and A[0]<=B[0] and all(x>=y for x,y in zip(A[1],B[1])) and ((glob and len(a)>len(b)) or A[0]<B[0] or A[1]!=B[1])
    per={k for k in F if not any(dom(j,k,False) for j in F)}
    glob={k for k in F if not any(dom(j,k,True) for j in F)}
    return entries,F,per,glob
def verify(actual,entries,F,per,glob):
    if actual["evaluated_subset_count"]!=len(entries) or actual["feasible_subset_count"]!=len(F) or tuple(actual["required_complete_support"])!=entries[()][1]:bad("INVARIANT_FAILURE")
    def compare(rows,want):
        if len(rows)!=len(want) or {tuple(r["optional_columns"]) for r in rows}!=want:bad("INVARIANT_FAILURE")
        for r in rows:
            c,s,_=entries[tuple(r["optional_columns"])]
            if r["optional_cost"]!=c or tuple(r["complete_support"])!=s:bad("INVARIANT_FAILURE")
    if len(actual["frontier_by_optional_count"])!=len(max(entries,key=len))+1:bad("INVARIANT_FAILURE")
    for k,g in enumerate(actual["frontier_by_optional_count"]):
        if g["optional_count"]!=k or g["feasible_subset_count"]!=sum(len(x)==k for x in F):bad("INVARIANT_FAILURE")
        compare(g["subsets"],{x for x in per if len(x)==k})
    compare(actual["global_frontier"],glob)
def status(n,d):return "never" if n==0 else "always" if n==d else "sometimes"
def membership(flags,feasible):
    n=len(flags);k=sum(flags);d=sum(feasible)
    if any(a and not b for a,b in zip(flags,feasible)):bad("INVARIANT_FAILURE")
    return dict(completion_count=k,status=status(k,n),feasible_completion_denominator=d,conditional_among_feasible_status=status(k,d) if d else None,positive_witness_mask=next((i for i,x in enumerate(flags) if x),None),negative_witness_mask=next((i for i,x in enumerate(flags) if not x),None),feasible_negative_witness_mask=next((i for i,(a,b) in enumerate(zip(flags,feasible)) if b and not a),None))
def audit(req):
    if type(req) is not dict or set(req)!={"snapshot","snapshot_sha256","uncertain_cells"}:bad()
    spec=req["snapshot"];preflight(spec)
    if req["snapshot_sha256"]!=digest(spec):bad("SNAPSHOT_BINDING")
    baseline=up.audit(spec)
    cells=nominations(req["uncertain_cells"],spec,baseline)
    N=1<<len(cells);K=1<<len(spec["candidates"]);rows=sum(len(g["rows"]) for g in spec["strata"])
    if N*K*max(1,rows)>MAX_SUPPORT_WORK:bad("WORK_CAP")
    results=[];receipts=[]
    for mask in range(N):
        # Ephemeral boolean used *only* as a nonnull availability indicator to
        # actual original A; never output a replacement row or imputed value.
        hypothetical=copy.deepcopy(spec)
        groups={g["stratum_id"]:g for g in hypothetical["strata"]}
        for i,c in enumerate(cells):
            if mask&(1<<i):groups[c["stratum_id"]]["rows"][c["row_index"]][c["column"]]=True
        actual=baseline if mask==0 else up.audit(hypothetical)
        independent_result=independent(spec,baseline,cells,mask)
        verify(actual,*independent_result);results.append(independent_result)
        receipts.append(dict(mask=mask,frontier_sha256=digest(actual),feasible_subset_count=actual["feasible_subset_count"],global_frontier_count=len(actual["global_frontier"]),per_cardinality_counts=[len(g["subsets"]) for g in actual["frontier_by_optional_count"]]))
    if digest(spec)!=req["snapshot_sha256"]:bad("INVARIANT_FAILURE")
    subsets=[]
    for cols in sorted(results[0][0],key=lambda x:(len(x),x)):
        vectors=[r[0][cols][1] for r in results]
        lo=[min(v[j] for v in vectors) for j in range(len(vectors[0]))]
        hi=[max(v[j] for v in vectors) for j in range(len(vectors[0]))]
        F=[cols in r[1] for r in results]
        P=[cols in r[2] for r in results]
        G=[cols in r[3] for r in results]
        subsets.append(dict(optional_columns=list(cols),optional_cost=results[0][0][cols][0],baseline_support=list(vectors[0]),support_lower=lo,support_upper=hi,lower_witness_masks=[next(i for i,v in enumerate(vectors) if v[j]==m) for j,m in enumerate(lo)],upper_witness_masks=[next(i for i,v in enumerate(vectors) if v[j]==m) for j,m in enumerate(hi)],feasibility=membership(F,F),per_cardinality_nondominated=membership(P,F),global_nondominated=membership(G,F)))
    result=dict(schema="pocket.lattice.l06.availability_robustness.v1",scope="Caller-declared Cartesian hypothetical availability states of nominated absent/null cells only; no probability, actual observation, imputation, correlation or selection inferred.",snapshot_sha256=req["snapshot_sha256"],uncertain_cells=cells,completion_count=N,support_work_upper=N*K*max(1,rows),support_work_limit=MAX_SUPPORT_WORK,baseline_frontier=baseline,baseline_frontier_sha256=digest(baseline),actual_frontier_receipts=receipts,subsets=subsets,dependency_pins=PINS)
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
