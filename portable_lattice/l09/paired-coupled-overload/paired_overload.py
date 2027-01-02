"""Fixed explicitly paired finite schedule comparison on same supplied demand/window."""
import hashlib,itertools,json,sys,types
from collections import Counter
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
PINS=(
("coupled-overload-runs/overload_runs.py",10315,"b42f8e0a63d70edab204c4854c07168491efc79a16d02ede9df853426be5b41a"),
("local-coupled-exposure/local_exposure.py",9940,"e7231011c5fb36b9382b19389ea242c362708c8d10f88c1879a6e1171ee0528a"),
("coupled-capacity/coupled_capacity.py",10914,"20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713"),
("capacity-envelope/envelope.py",9560,"787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"),
("interval_ledger.py",6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"),
)
MAX_INPUT=2*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_PAIRS=4096
MAX_RULES=8
METRICS=("overload_duration","deficit_unit_time","unused_unit_time","capacity_unit_time")
PAIR=("both_overload","left_only","right_only","neither_overload")
def check(v):
    if not v:raise ValueError("INVALID_INPUT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
checked=[]
try:
    for rel,n,h in PINS:
        p=BASE/rel
        if p.is_symlink():raise ValueError()
        with p.open("rb") as f:b=f.read(n+1)
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise ValueError()
        checked.append((p,b))
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
p,b=checked[0];e=types.ModuleType("reviewed_overload_runs");e.__file__=str(p)
exec(compile(b,str(p),"exec",dont_inherit=True),e.__dict__)
del checked,b
def keys(v,k):check(type(v) is dict and set(v)==set(k))
def metrics(v):return {k:None if x is None else str(x) for k,x in zip(METRICS,v)}
def mkey(m):return tuple(None if m[k] is None else int(m[k]) for k in METRICS)
def mrows(counts,key_name="combination_count"):
    return [dict(global_metrics=metrics(v),**{key_name:n}) for v,n in sorted(counts.items(),key=lambda x:canon(x[0]))]
def qualified(side):
    keys(side,("run_request","run_receipt_sha256"));q=side["run_request"]
    check(len(canon(q))<=524288)
    report=e.audit(q)
    check(type(side["run_receipt_sha256"]) is str and side["run_receipt_sha256"]==digest(report))
    cq=q["local_request"]["coupled_request"]
    return cq,report
def domain(cq):
    chosen={x["schedule_ordinal"]:x["values"] for x in cq["choices"]}
    return [chosen.get(i,[s["min_capacity"]]) for i,s in enumerate(cq["request"]["schedule"])]
def rules(raw,ld,rd):
    check(type(raw) is list and 1<=len(raw)<=MAX_RULES);left=set();right=set();out=[]
    for x in raw:
        keys(x,("left_ordinal","right_ordinal","allowed_pairs"));i,j=x["left_ordinal"],x["right_ordinal"]
        check(type(i) is int and type(j) is int and 0<=i<len(ld) and 0<=j<len(rd) and i not in left and j not in right)
        left.add(i);right.add(j);v=x["allowed_pairs"];check(type(v) is list and 1<=len(v)<=MAX_PAIRS)
        allowed=[]
        for p in v:
            keys(p,("left_capacity","right_capacity"));l,r=p["left_capacity"],p["right_capacity"]
            check(type(l) is int and type(r) is int and l in ld[i] and r in rd[j]);allowed.append((l,r))
        check(allowed==sorted(set(allowed)));out.append((i,j,set(allowed)))
    return out
def cells(l,r):
    lo,hi=l["window"];pts={lo,hi};loads=l["intervals"]
    for z in loads:
        a,b=max(lo,z["start"]),min(hi,z["end"])
        if a<b:pts.update((a,b))
    for q in (l,r):
        for s in q["schedule"]:pts.update((s["start"],s["end"]))
    ordered=sorted(pts);out=[]
    for a,b in zip(ordered,ordered[1:]):
        li=next((i for i,s in enumerate(l["schedule"]) if s["start"]<=a<s["end"]),None)
        ri=next((i for i,s in enumerate(r["schedule"]) if s["start"]<=a<s["end"]),None)
        load=sum(s["weight"] for s in loads if s["start"]<=a<s["end"])
        out.append((a,b,load,li,ri))
    return out
def feasible(v,cq):
    ss=cq["request"]["schedule"]
    for r in cq["rules"]:
        ids=r["ordinals"]
        if r["kind"]=="equal":
            if len({v[i] for i in ids})>1:return False
        else:
            x=sum(v[i]*(ss[i]["end"]-ss[i]["start"]) for i in ids)
            if not int(r["min_unit_time"])<=x<=int(r["max_unit_time"]):return False
    return True
def geometry(cells,vals):
    # vals are None on unknown coverage, otherwise exact deficit; no
    # inferred zero capacity. Merge touching known-overload cells only.
    runs=[];i=0;state=lambda v:"unknown" if v is None else "overload" if v>0 else "known_nonoverload"
    while i<len(cells):
        if vals[i] is None or vals[i]==0:i+=1;continue
        j=i
        while i<len(cells) and vals[i] is not None and vals[i]>0:i+=1
        runs.append((cells[j][0],cells[i-1][1],"window" if j==0 else state(vals[j-1]),"window" if i==len(cells) else state(vals[i])))
    return tuple(runs)
def scenario_cases(cq,report,grid,which,dom):
    cases=[];counts=Counter();run_counts=Counter();seen=0
    for vector in itertools.product(*dom):
        seen+=1
        if not feasible(vector,cq):continue
        g=[0,0,0,0];deficits=[];known=0
        for a,b,load,li,ri in grid:
            i=li if which=="left" else ri
            if i is None:deficits.append(None);continue
            cap=vector[i];v=max(0,load-cap);duration=b-a;known+=duration;deficits.append(v)
            g[0]+=duration*(v>0);g[1]+=duration*v;g[2]+=duration*max(0,cap-load);g[3]+=duration*cap
        glob=tuple(g) if known else (None,)*4;geom=geometry(grid,deficits)
        if known:check(sum(b-a for a,b,_,_ in geom)==glob[0])
        cases.append((vector,tuple(deficits),glob));counts[glob]+=1;run_counts[geom,glob]+=1
    expected={}
    for row in report["run_patterns"]:
        geom=tuple((z["start"],z["end"],z["left_barrier"],z["right_barrier"]) for z in row["runs"])
        g=mkey(row["global_metrics"])
        check(all(z["duration"]==z["end"]-z["start"] for z in row["runs"]))
        check((row["run_count"],row["longest_run_duration"],row["first_known_onset"],row["last_known_end"])==
              (len(geom) if report["known_duration"] else None,max((b-a for a,b,_,_ in geom),default=0) if report["known_duration"] else None,geom[0][0] if geom else None,geom[-1][1] if geom else None))
        check((geom,g) not in expected);expected[geom,g]=row["combination_count"]
    check(run_counts==expected and seen==report["candidate_combination_count"] and len(cases)==report["feasible_combination_count"])
    return cases,counts
def audit(req):
    keys(req,("left","right","pair_rules"))
    l,le=qualified(req["left"]);r,re=qualified(req["right"])
    lr,rr=l["request"],r["request"]
    check(canon(l["units"])==canon(r["units"]) and lr["window"]==rr["window"])
    check(canon(sorted(lr["intervals"],key=lambda z:z["id"]))==canon(sorted(rr["intervals"],key=lambda z:z["id"])))
    ld,rd=domain(l),domain(r);links=rules(req["pair_rules"],ld,rd)
    grid=cells(lr,rr);coverage=dict(both_known=0,left_only=0,right_only=0,both_unknown=0)
    for a,b,load,li,ri in grid:coverage["both_known" if li is not None and ri is not None else "left_only" if li is not None else "right_only" if ri is not None else "both_unknown"]+=b-a
    check(sum(coverage.values())==lr["window"][1]-lr["window"][0])
    check(coverage["both_known"]+coverage["left_only"]==le["known_duration"] and coverage["both_known"]+coverage["right_only"]==re["known_duration"])
    check(coverage["right_only"]+coverage["both_unknown"]==le["unknown_duration"] and coverage["left_only"]+coverage["both_unknown"]==re["unknown_duration"])
    lc,lm=scenario_cases(l,le,grid,"left",ld);rc,rm=scenario_cases(r,re,grid,"right",rd)
    candidate=len(lc)*len(rc);check(candidate<=MAX_PAIRS)
    joint=Counter();pl=Counter();pr=Counter();compatible=0
    common=coverage["both_known"]
    for lv,ls,lg in lc:
        for rv,rs,rg in rc:
            if any((lv[i],rv[j]) not in allowed for i,j,allowed in links):continue
            compatible+=1;pl[lg]+=1;pr[rg]+=1
            dt=[0]*4;deficit=[0]*4;runs=[]
            for (a,b,load,li,ri),x,y in zip(grid,ls,rs):
                if x is None or y is None:continue
                duration=b-a;k=0 if x and y else 1 if x else 2 if y else 3
                dt[k]+=duration;deficit[0]+=duration*x;deficit[1]+=duration*y
                if k==0:
                    deficit[2]+=duration*x;deficit[3]+=duration*y
                    if runs and runs[-1][1]==a:runs[-1]=(runs[-1][0],b)
                    else:runs.append((a,b))
            check(sum(dt)==common and sum(b-a for a,b in runs)==dt[0])
            joint[(lg,rg,tuple(dt) if common else (None,)*4,tuple(deficit) if common else (None,)*4,tuple(runs))]+=1
    check(sum(joint.values())==compatible==sum(pl.values())==sum(pr.values()))
    result=[]
    for (lg,rg,dt,df,geo),count in sorted(joint.items(),key=lambda x:canon(x[0])):
        result.append(dict(left_global_metrics=metrics(lg),right_global_metrics=metrics(rg),
            common_status_durations=None if not common else dict(zip(PAIR,dt)),
            common_deficits=None if not common else {k:str(v) for k,v in zip(("left","right","left_during_both","right_during_both"),df)},
            both_overload_runs=[dict(start=a,end=b) for a,b in geo],pair_count=count))
    out=dict(schema="pocket.lattice.l09.paired_coupled_overload.v1",
        scope="Explicit finite compatible pairs only; known-on-both overload co-occurrence, respective deficit arithmetic, no inferred dependence, pooled deficit, probability, allocation, recommendation or dispatch.",
        left_run_receipt_sha256=req["left"]["run_receipt_sha256"],right_run_receipt_sha256=req["right"]["run_receipt_sha256"],
        units=l["units"],window=lr["window"],pair_rules_sha256=digest(sorted(req["pair_rules"],key=lambda x:(x["left_ordinal"],x["right_ordinal"]))),
        coverage=coverage,standalone_feasible_counts=dict(left=len(lc),right=len(rc)),candidate_pair_count=candidate,compatible_pair_count=compatible,
        rejected_pair_count=candidate-compatible,comparison_available=bool(compatible and common),
        standalone_global_counts=dict(left=mrows(lm),right=mrows(rm)),paired_global_counts=dict(left=mrows(pl,"pair_count"),right=mrows(pr,"pair_count")),
        paired_joint=result,exact_e_run_geometry_parity=True,actual_allocation_performed=False)
    check(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=e.d.c.A._pairs,parse_int=e.d.c.A._integer,parse_float=e.d.c.A._forbidden,parse_constant=e.d.c.A._forbidden)
        res=audit(q);sys.stdout.buffer.write(canon(res)+b"\n");return 0
    except (ValueError,TypeError,UnicodeError,KeyError,OverflowError,RecursionError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
