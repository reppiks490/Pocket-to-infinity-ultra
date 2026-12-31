"""Exact conditional support fragility for explicit observed cell nominations."""
import copy,hashlib,json,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l06/availability-robustness/availability_robustness.py': {'bytes': 9543, 'git_blob': 'e54f028fa721a26ac4d023e97360be804ba0817e', 'sha256': '8f9da8512fd63f0f39a3c65612a31e02ccfb7dae9ab41983d17596ba00a8eb84'}, 'portable_lattice/l06/missingness.py': {'bytes': 6459, 'git_blob': '5480f583f5a1188ffa47b9cbc346a259677da936', 'sha256': 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'}, 'portable_lattice/l06/observed-frontier/observed_frontier.py': {'bytes': 8842, 'git_blob': '8656165fdf1dadb0ec93febbdee6c7414e33d269', 'sha256': 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'}}
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
buffers={}
try:
    for path,pin in PINS.items():
        with (ROOT/path).open("rb") as f:b=f.read(pin["bytes"]+1)
        if len(b)!=pin["bytes"] or hashlib.sha256(b).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l06/availability-robustness/availability_robustness.py"
up=types.ModuleType("_reviewed_l06_availability");up.__file__=str(ROOT/path)
exec(compile(buffers[path],up.__file__,"exec",dont_inherit=True),up.__dict__)
del buffers
def audit(req):
    if type(req) is not dict or set(req)!={"availability_request","availability_receipt_sha256","nominated_observed_cells","selected_optional_columns"}:bad()
    r=req["availability_request"];cols=req["selected_optional_columns"]
    if type(r) is not dict or r.get("uncertain_cells")!=[]:bad("BASELINE_GATE")
    if type(cols) is not list or any(type(c) is not str for c in cols) or len(set(cols))!=len(cols) or len(cols)>6:bad("SUBSET_GATE")
    try:actual=up.audit(r)
    except up.Refused as e:bad(str(e))
    if req["availability_receipt_sha256"]!=digest(actual):bad("RECEIPT_BINDING")
    if actual["completion_count"]!=1:bad("INVARIANT_FAILURE")
    s=r["snapshot"];cols=sorted(cols)
    selected=next((x for x in actual["subsets"] if x["optional_columns"]==cols),None)
    if selected is None:bad("SUBSET_GATE")
    fields=sorted(s["required_columns"]+cols);allowed=set(s["required_columns"])|{c["column"] for c in s["candidates"]}
    groups=sorted(s["strata"],key=lambda g:g["stratum_id"]);lookup={g["stratum_id"]:g for g in groups}
    cells=req["nominated_observed_cells"]
    if type(cells) is not list or len(cells)>6:bad("NOMINATION_GATE")
    seen=set()
    for c in cells:
        if type(c) is not dict or set(c)!={"stratum_id","row_index","column"}:bad("NOMINATION_GATE")
        g,i,k=c["stratum_id"],c["row_index"],c["column"]
        if type(g) is not str or g not in lookup or type(i) is not int or not 0<=i<len(lookup[g]["rows"]) or type(k) is not str or k not in allowed or (g,i,k) in seen:bad("NOMINATION_GATE")
        if lookup[g]["rows"][i].get(k) is None:bad("NOMINATION_GATE")
        seen.add((g,i,k))
    cells=sorted(cells,key=lambda c:(c["stratum_id"],c["row_index"],c["column"]))
    N=1<<len(cells);orig=digest(s)
    # Geometry of baseline complete rows independent of actual A.
    complete=[{i for i,row in enumerate(g["rows"]) if all(row.get(k) is not None for k in fields)} for g in groups]
    baseline=[len(v) for v in complete]
    if selected["baseline_support"]!=baseline or selected["support_lower"]!=baseline or selected["support_upper"]!=baseline:bad("INVARIANT_FAILURE")
    vectors=[];losses=[];receipts=[]
    for m in range(N):
        # Detached source copy, no imputation or original mutation. Actual A
        # projection moves selected columns to required, preserving all rows
        # and per-stratum thresholds. If required projection is empty keep one
        # original optional candidate solely to satisfy A's nonempty schema;
        # only its required support (empty conjunction) is used.
        hypothetical=dict(required_columns=fields,candidates=[] if fields else s["candidates"][:1],strata=copy.deepcopy(s["strata"]))
        hyp_lookup={g["stratum_id"]:g for g in hypothetical["strata"]}
        lost=[{} for g in groups]
        group_indices={g["stratum_id"]:j for j,g in enumerate(groups)}
        for bit,c in enumerate(cells):
            if m&(1<<bit):
                g,i,k=c["stratum_id"],c["row_index"],c["column"]
                del hyp_lookup[g]["rows"][i][k]
                j=group_indices[g]
                if k in fields and i in complete[j]:lost[j].setdefault(i,[]).append(bit)
        independently=[baseline[j]-len(v) for j,v in enumerate(lost)]
        projection=up.up.audit(hypothetical)
        if projection["required_complete_support"]!=independently or [x["row_count"] for x in projection["strata"]]!=[len(g["rows"]) for g in groups] or projection["required_feasible"]!=all(n>=g["minimum_complete"] for n,g in zip(independently,groups)):bad("INVARIANT_FAILURE")
        vectors.append(independently);losses.append(lost);receipts.append(dict(mask=m,projected_frontier_sha256=digest(projection)))
    if digest(s)!=orig:bad("INVARIANT_FAILURE")
    flags=[[v[j]>=g["minimum_complete"] for v in vectors] for j,g in enumerate(groups)]
    global_flags=[all(row[m] for row in flags) for m in range(N)]
    if selected["feasibility"]["completion_count"]!=int(global_flags[0]):bad("INVARIANT_FAILURE")
    def neighbors(m,upward):return [m^(1<<j) for j in range(len(cells)) if bool(m&(1<<j))!=upward]
    edges=0
    for m in range(N):
        for n in neighbors(m,True):
            edges+=1
            if any(a<b or a-b>1 for a,b in zip(vectors[m],vectors[n])):bad("INVARIANT_FAILURE")
    def region(good,indices):
        sufficient=[];insufficient=[]
        for m in range(N):
            if not good[m] and all(good[n] for n in neighbors(m,False)):
                ob=[]
                for j in indices:
                    g=groups[j];n=vectors[m][j]
                    if n<g["minimum_complete"]:
                        ob.append(dict(stratum_id=g["stratum_id"],support=n,baseline_support=baseline[j],threshold=g["minimum_complete"],shortfall=g["minimum_complete"]-n,baseline_shortfall=max(0,g["minimum_complete"]-baseline[j]),baseline_incomplete_row_count=len(g["rows"])-baseline[j],newly_lost_rows=[dict(row_index=i,nomination_bits=bits) for i,bits in sorted(losses[m][j].items())]))
                if not ob:bad("INVARIANT_FAILURE")
                insufficient.append(dict(mask=m,loss_caused=good[0],neighbor_masks=neighbors(m,False),obstructions=ob))
            if good[m] and not any(good[n] for n in neighbors(m,True)):
                sufficient.append(dict(mask=m,neighbor_masks=neighbors(m,True)))
        status="baseline_insufficient" if not good[0] else "unbreakable_with_nominations" if all(good) else "conditional_breakable"
        return dict(status=status,sufficient_count=sum(good),insufficient_count=N-sum(good),minimal_insufficient=insufficient,maximal_sufficient=sufficient)
    strata=[dict(stratum_id=g["stratum_id"],row_count=len(g["rows"]),threshold=g["minimum_complete"],**region(flags[j],[j])) for j,g in enumerate(groups)]
    out=dict(schema="pocket.lattice.l06.observed_support_fragility.v1",scope="Conditional hypothetical observed-cell unavailability only; no actual source removal, imputation, selection, ranking, probability or recommendation.",snapshot_sha256=orig,availability_receipt_sha256=digest(actual),selected_optional_columns=cols,nominated_observed_cells=cells,completion_count=N,monotonic_edges_checked=edges,baseline_support=baseline,support_lower=vectors[-1],support_upper=baseline,support_vectors=vectors,actual_projected_receipts=receipts,global_=region(global_flags,range(len(groups))),strata=strata,dependency_pins=PINS)
    out["global"]=out.pop("global_")
    if len(canon(out).encode("ascii"))>4*1024*1024:bad("OUTPUT_CAP")
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(524289)
        if len(raw)>524288:bad()
        m=up.up.missingness
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=m._object,parse_int=m._integer,parse_float=m._real,parse_constant=m._constant)
        result=audit(req)
    except Refused as e:
        print(canon({"error":str(e)}),file=sys.stderr);return 2
    except (ValueError,TypeError,RuntimeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
