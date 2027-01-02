"""Exact bounded conditional local support over supplied finite paired capacity scenarios."""
import hashlib,itertools,json,sys
from collections import Counter
from pathlib import Path
from types import ModuleType
BASE=Path(__file__).resolve().parent.parent
PINS=(
("paired-coupled-overload/paired_overload.py",11084,"a57c9b26f99aa61af50c2eeb2d2271a4fdfa66f698f714ddb63551320b9684e8"),
("coupled-overload-runs/overload_runs.py",10315,"b42f8e0a63d70edab204c4854c07168491efc79a16d02ede9df853426be5b41a"),
("local-coupled-exposure/local_exposure.py",9940,"e7231011c5fb36b9382b19389ea242c362708c8d10f88c1879a6e1171ee0528a"),
("coupled-capacity/coupled_capacity.py",10914,"20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713"),
("capacity-envelope/envelope.py",9560,"787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"),
("interval_ledger.py",6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"))
MAX_INPUT=3*1024*1024
MAX_OUTPUT=8*1024*1024
S=("both_overload","left_only","right_only","neither_overload")
M=("overload_duration","deficit_unit_time","unused_unit_time","capacity_unit_time")
DF=("left","right","left_during_both","right_during_both")
COND=("left_common_deficit","right_common_deficit","both_overload_duration")
def require(x):
    if not x:raise ValueError("INVALID_CONDITIONED_SUPPORT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def pins():
    out=[]
    for rel,n,h in PINS:
        p=BASE/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
    return out
try:
    p,b=pins()[0];F=ModuleType("_l09_exact_paired_F");F.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),F.__dict__)
except (ValueError,OSError,ImportError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def uint(x):
    require(type(x) is str and 1<=len(x)<=30 and x.isascii() and x.isdecimal() and (len(x)==1 or x[0]!="0"))
    return int(x)
def parse_condition(x):
    exact(x,[k+"_"+bound for k in COND for bound in ("min","max")])
    out=[(uint(x[k+"_min"]),uint(x[k+"_max"])) for k in COND]
    require(all(a<=b for a,b in out));return out
def mkey(x):return tuple(None if x[k] is None else int(x[k]) for k in M)
def fkey(x):
    d=x["common_status_durations"];f=x["common_deficits"]
    return (mkey(x["left_global_metrics"]),mkey(x["right_global_metrics"]),
            tuple(d[k] for k in S) if d is not None else (None,)*4,
            tuple(int(f[k]) for k in DF) if f is not None else (None,)*4,
            tuple((r["start"],r["end"]) for r in x["both_overload_runs"]))
def model(side):return side["run_request"]["local_request"]["coupled_request"]
def scenarios(c,grid,side):
    q=c["request"];ss=q["schedule"];dom={r["schedule_ordinal"]:r["values"] for r in c["choices"]};out=[]
    for v in itertools.product(*(dom.get(i,[s["min_capacity"]]) for i,s in enumerate(ss))):
        good=True
        for z in c["rules"]:
            ids=z["ordinals"]
            if z["kind"]=="equal":good &= len({v[j] for j in ids})==1
            else:
                t=sum(v[j]*(ss[j]["end"]-ss[j]["start"]) for j in ids)
                good &= int(z["min_unit_time"])<=t<=int(z["max_unit_time"])
        if not good:continue
        deficits=[];g=[0]*4;known=False
        for a,b,l,li,ri in grid:
            idx=li if side==0 else ri
            if idx is None:deficits.append(None);continue
            known=True;cap=v[idx];d=max(0,l-cap);dt=b-a;deficits.append(d)
            g[0]+=dt*bool(d);g[1]+=dt*d;g[2]+=dt*max(0,cap-l);g[3]+=dt*cap
        out.append((v,deficits,tuple(g) if known else (None,)*4))
    return out
def code(x,y):return None if x is None or y is None else 0 if x and y else 1 if x else 2 if y else 3
def stats(grid,ls,rs,indices):
    d=[0]*4;f=[0]*4;runs=[]
    for i in indices:
        a,b,*_=grid[i];x,y=ls[i],rs[i];j=code(x,y)
        if j is None:continue
        dt=b-a;d[j]+=dt;f[0]+=dt*x;f[1]+=dt*y
        if j==0:
            f[2]+=dt*x;f[3]+=dt*y
            if runs and runs[-1][1]==a:runs[-1]=(runs[-1][0],b)
            else:runs.append((a,b))
    if not sum(d):return (None,)*4,(None,)*4,()
    return tuple(d),tuple(f),tuple(runs)
def support(counts,n,known):
    require(sum(counts)==(n if known else 0))
    state="unavailable_unknown_coverage" if not known else "unavailable_empty_pair_set" if not n else "never" if not counts[0] else "guaranteed" if counts[0]==n else "possible"
    return dict(state_counts=dict(zip(S,counts)),both_overload_support=state,pair_count=n)
def distribution(cnt):
    return [dict(status_durations=None if key[0][0] is None else dict(zip(S,key[0])),
                 respective_deficits=None if key[1][0] is None else dict(zip(DF,map(str,key[1]))),pair_count=n)
            for key,n in sorted(cnt.items(),key=lambda it:canon(it[0]))]
def audit(req):
    pins();exact(req,("paired_request","paired_receipt_sha256","condition","subintervals"));require(len(canon(req))<=MAX_INPUT)
    bounds=parse_condition(req["condition"])
    q=req["paired_request"];expected=req["paired_receipt_sha256"];require(type(expected) is str and len(expected)==64)
    report=F.audit(q);require(sha(report)==expected)
    l,r=model(q["left"]),model(q["right"]);lr,rr=l["request"],r["request"];lo,hi=lr["window"]
    spans=req["subintervals"];require(type(spans) is list and 1<=len(spans)<=16)
    ids=set();ss=[]
    for z in spans:
        exact(z,("id","start","end"));i=z["id"];a,b=z["start"],z["end"]
        require(type(i) is str and 1<=len(i)<=128 and bool(i.strip()) and not any(0xD800<=ord(c)<=0xDFFF for c in i) and i not in ids)
        require(type(a) is int and type(b) is int and lo<=a<b<=hi)
        ids.add(i);ss.append((a,b,i))
    ss.sort();require(all(b<=c for (_,b,_),(c,_,_) in zip(ss,ss[1:])))
    pts={lo,hi}|{x for a,b,i in ss for x in (a,b)}
    for z in lr["intervals"]:
        a,b=max(lo,z["start"]),min(hi,z["end"])
        if a<b:pts.update((a,b))
    for data in (lr,rr):
        for s in data["schedule"]:pts.update((s["start"],s["end"]))
    xs=sorted(pts);grid=[]
    for a,b in zip(xs,xs[1:]):
        idx=[next((i for i,s in enumerate(d["schedule"]) if s["start"]<=a<s["end"]),None) for d in (lr,rr)]
        load=sum(z["weight"] for z in lr["intervals"] if z["start"]<=a<z["end"]);grid.append((a,b,load,*idx))
    known=[li is not None and ri is not None for a,b,l0,li,ri in grid]
    coverage=dict(both_known=0,left_only=0,right_only=0,both_unknown=0)
    for a,b,_,li,ri in grid:coverage["both_known" if li is not None and ri is not None else "left_only" if li is not None else "right_only" if ri is not None else "both_unknown"]+=b-a
    require(coverage==report["coverage"])
    candidates=report["candidate_pair_count"];require(candidates<=4096 and max(1,candidates)*len(grid)<=2_000_000)
    lc=scenarios(l,grid,0);rc=scenarios(r,grid,1)
    require(len(lc)*len(rc)==candidates and dict(left=len(lc),right=len(rc))==report["standalone_feasible_counts"])
    links=[(p["left_ordinal"],p["right_ordinal"],{(z["left_capacity"],z["right_capacity"]) for z in p["allowed_pairs"]}) for p in q["pair_rules"]]
    indices=[list(i for i,(a,b,*_) in enumerate(grid) if x<=a<b<=y) for x,y,_ in ss]
    uc=[[0]*4 for _ in grid];qc=[[0]*4 for _ in grid];ud=[Counter() for _ in ss];qd=[Counter() for _ in ss]
    joint=Counter();compatible=qualified=unknown=0
    for lv,ls,lg in lc:
        for rv,rs,rg in rc:
            if any((lv[i],rv[j]) not in allowed for i,j,allowed in links):continue
            compatible+=1;dur,df,runs=stats(grid,ls,rs,range(len(grid)))
            joint[(lg,rg,dur,df,runs)]+=1
            qualifies=False
            if dur[0] is None:unknown+=1
            else:qualifies=all(a<=v<=b for (a,b),v in zip(bounds,(df[0],df[1],dur[0])))
            qualified+=qualifies
            for i,(x,y) in enumerate(zip(ls,rs)):
                j=code(x,y)
                if j is not None:
                    uc[i][j]+=1
                    if qualifies:qc[i][j]+=1
            for j,ix in enumerate(indices):
                dt,df,_=stats(grid,ls,rs,ix);ud[j][dt,df]+=1
                if qualifies:qd[j][dt,df]+=1
    expected_joint=Counter()
    for z in report["paired_joint"]:expected_joint[fkey(z)]+=z["pair_count"]
    require(joint==expected_joint and compatible==report["compatible_pair_count"] and sum(joint.values())==compatible)
    require(qualified+unknown<=compatible)
    subs=[]
    for j,(a,b,i) in enumerate(ss):
        ix=indices[j];known_duration=sum(grid[t][1]-grid[t][0] for t in ix if known[t])
        require(sum(grid[t][1]-grid[t][0] for t in ix)==b-a and sum(ud[j].values())==compatible and sum(qd[j].values())==qualified)
        cells=[dict(start=grid[t][0],end=grid[t][1],common_known=known[t],
                    unconditioned=support(uc[t],compatible,known[t]),conditioned=support(qc[t],qualified,known[t])) for t in ix]
        subs.append(dict(id=i,start=a,end=b,common_known_duration=known_duration,withheld_unknown_duration=b-a-known_duration,
                    unconditioned_distribution=distribution(ud[j]),conditioned_distribution=distribution(qd[j]),cells=cells))
    availability="no_compatible_pairs" if not compatible else "no_common_known_coverage" if not coverage["both_known"] else "no_qualified_pairs" if not qualified else "available"
    out=dict(schema="pocket.lattice.l09.conditioned_paired_support.v1",scope="Caller-declared exact finite paired common-metric condition; mathematical local support, not probability, allocation or recommendation.",
             input_sha256=sha(req),paired_receipt_sha256=expected,window=lr["window"],coverage=coverage,
             candidate_pair_count=candidates,compatible_pair_count=compatible,qualified_pair_count=qualified,
             unavailable_common_metric_pair_count=unknown,condition_failed_pair_count=compatible-qualified-unknown,availability=availability,
             subintervals=subs,actual_allocation_performed=False,probability_inferred=False,exact_f_joint_parity=True)
    require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        a=F.e.d.c.A
        q=json.loads(raw.decode("utf8","strict"),object_pairs_hook=a._pairs,parse_int=a._integer,parse_float=a._forbidden,parse_constant=a._forbidden)
        sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_CONDITIONED_SUPPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
