"""Exact conditional availability antichains for one caller-selected subset."""
import hashlib,json,sys,types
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
    if type(req) is not dict or set(req)!={"availability_request","availability_receipt_sha256","selected_optional_columns"}:bad()
    r=req["availability_request"];cols=req["selected_optional_columns"]
    if type(cols) is not list or any(type(c) is not str for c in cols) or len(set(cols))!=len(cols) or len(cols)>6:bad("SUBSET_GATE")
    try:actual=up.audit(r)
    except up.Refused as e:bad(str(e))
    if req["availability_receipt_sha256"]!=digest(actual):bad("RECEIPT_BINDING")
    cols=sorted(cols)
    selected=next((x for x in actual["subsets"] if x["optional_columns"]==cols),None)
    if selected is None:bad("SUBSET_GATE")
    cells=actual["uncertain_cells"];N=1<<len(cells)
    bits={(c["stratum_id"],c["row_index"],c["column"]):i for i,c in enumerate(cells)}
    s=r["snapshot"];groups=sorted(s["strata"],key=lambda g:g["stratum_id"]);fields=sorted(s["required_columns"]+cols)
    vectors=[];missing=[]
    for mask in range(N):
        counts=[];blockers=[]
        for g in groups:
            absent=[]
            for i,row in enumerate(g["rows"]):
                problems=[]
                for field in fields:
                    if field in row and row[field] is not None:continue
                    bit=bits.get((g["stratum_id"],i,field))
                    if bit is not None and mask&(1<<bit):continue
                    reason="nominated_unavailable" if bit is not None else "fixed_null" if field in row else "fixed_absent"
                    problems.append(dict(column=field,reason=reason,nomination_bit=bit))
                if problems:absent.append(dict(row_index=i,missing_fields=problems))
            counts.append(len(g["rows"])-len(absent));blockers.append(absent)
        vectors.append(counts);missing.append(blockers)
    lo=[min(v[j] for v in vectors) for j in range(len(groups))]
    hi=[max(v[j] for v in vectors) for j in range(len(groups))]
    good=[[v[j]>=g["minimum_complete"] for v in vectors] for j,g in enumerate(groups)]
    both=[all(row[m] for row in good) for m in range(N)]
    cert=selected["feasibility"];k=sum(both)
    if (actual["completion_count"]!=N or selected["baseline_support"]!=vectors[0] or selected["support_lower"]!=lo or selected["support_upper"]!=hi or cert["completion_count"]!=k or cert["status"]!=("never" if not k else "always" if k==N else "sometimes")):bad("INVARIANT_FAILURE")
    for j in range(len(groups)):
        if vectors[selected["lower_witness_masks"][j]][j]!=lo[j] or vectors[selected["upper_witness_masks"][j]][j]!=hi[j]:bad("INVARIANT_FAILURE")
    for key,want in [("positive_witness_mask",True),("negative_witness_mask",False)]:
        m=cert[key]
        if (m is None)!=(want not in both) or (m is not None and both[m]!=want):bad("INVARIANT_FAILURE")
    def neighbors(m,upward):
        return [m^(1<<j) for j in range(len(cells)) if bool(m&(1<<j))!=upward]
    edges=0
    for m in range(N):
        for n in neighbors(m,True):
            edges+=1
            if any(a>b for a,b in zip(vectors[m],vectors[n])):bad("INVARIANT_FAILURE")
    def region(flags,indices):
        minimal=[];maximal=[]
        for m in range(N):
            if flags[m] and not any(flags[n] for n in neighbors(m,False)):
                minimal.append(dict(mask=m,neighbor_masks=neighbors(m,False)))
            if not flags[m] and all(flags[n] for n in neighbors(m,True)):
                ob=[]
                for j in indices:
                    g=groups[j];count=vectors[m][j]
                    if count<g["minimum_complete"]:ob.append(dict(stratum_id=g["stratum_id"],support=count,threshold=g["minimum_complete"],shortfall=g["minimum_complete"]-count,incomplete_rows=missing[m][j]))
                if not ob:bad("INVARIANT_FAILURE")
                maximal.append(dict(mask=m,neighbor_masks=neighbors(m,True),obstructions=ob))
        return dict(sufficient_count=sum(flags),insufficient_count=N-sum(flags),minimal_sufficient=minimal,maximal_insufficient=maximal)
    strata=[dict(stratum_id=g["stratum_id"],threshold=g["minimum_complete"],row_count=len(g["rows"]),**region(good[j],[j])) for j,g in enumerate(groups)]
    result=dict(schema="pocket.lattice.l06.availability_certificates.v1",scope="Conditional explicit hypothetical availability states; no observed availability, actual selection, probability, or repair recommendation.",snapshot_sha256=r["snapshot_sha256"],availability_receipt_sha256=digest(actual),selected_optional_columns=cols,uncertain_cells=cells,completion_count=N,monotonic_edges_checked=edges,support_lower=lo,support_upper=hi,support_vectors=vectors,global_=region(both,range(len(groups))),strata=strata,dependency_pins=PINS)
    result["global"]=result.pop("global_")
    if len(canon(result).encode("ascii"))>4*1024*1024:bad("OUTPUT_CAP")
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(524289)
        if len(raw)>524288:bad()
        m=up.up.missingness
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=m._object,parse_int=m._integer,parse_float=m._real,parse_constant=m._constant)
        result=audit(req)
    except Refused as e:
        print(canon({"error":str(e)}),file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError,RuntimeError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
