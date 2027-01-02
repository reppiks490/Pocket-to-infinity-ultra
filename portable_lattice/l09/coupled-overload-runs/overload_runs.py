"""Exact finite known-domain overload run geometry; no real episode diagnosis."""
import hashlib,itertools,json,sys,types
from collections import Counter
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
D_PIN="e7231011c5fb36b9382b19389ea242c362708c8d10f88c1879a6e1171ee0528a"
C_PIN="20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713"
A_PIN="787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"
ROOT_PIN="8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"
MAX_INPUT=524288
MAX_OUTPUT=2*1024*1024
METRICS=("overload_duration","deficit_unit_time","unused_unit_time","capacity_unit_time")
def pin(p,n,h):
    with p.open("rb") as f:b=f.read(n+1)
    if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise ValueError()
    return b
d_path=BASE/"local-coupled-exposure"/"local_exposure.py"
try:
    root=pin(BASE/"interval_ledger.py",6380,ROOT_PIN)
    a=pin(BASE/"capacity-envelope"/"envelope.py",9560,A_PIN)
    c=pin(BASE/"coupled-capacity"/"coupled_capacity.py",10914,C_PIN)
    b=pin(d_path,9940,D_PIN)
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
d=types.ModuleType("reviewed_local_exposure");d.__file__=str(d_path)
exec(compile(b,str(d_path),"exec",dont_inherit=True),d.__dict__)
del root,a,c,b
def check(v):
    if not v:raise ValueError("INVALID_INPUT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def metrics(v):return {k:None if z is None else str(z) for k,z in zip(METRICS,v)}
def mkey(m):return tuple(None if m[k] is None else int(m[k]) for k in METRICS)
def mbounds(v):
    return {k:dict(min=str(min(x[j] for x in v)),max=str(max(x[j] for x in v))) for j,k in enumerate(METRICS)}
def timeline(r):
    lo,hi=r["window"];ss=r["schedule"];demand=r["intervals"];cuts={lo,hi}
    for row in demand:
        a,b=max(lo,row["start"]),min(hi,row["end"])
        if a<b:cuts.update((a,b))
    for row in ss:cuts.update((row["start"],row["end"]))
    pts=sorted(cuts);out=[]
    for a,b in zip(pts,pts[1:]):
        active=[i for i,s in enumerate(ss) if s["start"]<=a<s["end"]]
        check(len(active)<=1)
        load=sum(z["weight"] for z in demand if z["start"]<=a<z["end"])
        out.append((a,b,active[0] if active else None,load))
    return out
def feasible(v,ss,rules):
    for r in rules:
        ids=r["ordinals"]
        if r["kind"]=="equal":
            if len({v[i] for i in ids})!=1:return False
        else:
            total=sum(v[i]*(ss[i]["end"]-ss[i]["start"]) for i in ids)
            if total<int(r["min_unit_time"]) or total>int(r["max_unit_time"]):return False
    return True
def run_geometry(cells,states):
    out=[];i=0
    while i<len(cells):
        if states[i]!="overload":i+=1;continue
        first=i
        while i<len(cells) and states[i]=="overload":i+=1
        start,end=cells[first][0],cells[i-1][1]
        left="window" if first==0 else states[first-1]
        right="window" if i==len(cells) else states[i]
        check(left in ("window","unknown","known_nonoverload") and right in ("window","unknown","known_nonoverload"))
        out.append((start,end,left,right))
    return tuple(out)
def audit(req):
    check(type(req) is dict and set(req)=={"local_request","local_receipt_sha256"})
    q=req["local_request"];prior=d.audit(q)
    check(type(req["local_receipt_sha256"]) is str and req["local_receipt_sha256"]==digest(prior))
    cq=q["coupled_request"];c=d.c.audit(cq)
    check(digest(c)==prior["coupled_receipt_sha256"]==q["coupled_receipt_sha256"])
    r=cq["request"];ss=r["schedule"];cells=timeline(r)
    known=sum(b-a for a,b,i,l in cells if i is not None);unknown=sum(b-a for a,b,i,l in cells if i is None)
    kd=sum((b-a)*l for a,b,i,l in cells if i is not None);ud=sum((b-a)*l for a,b,i,l in cells if i is None)
    check(known==prior["known_duration"] and unknown==prior["unknown_duration"] and str(kd)==prior["known_demand_unit_time"] and str(ud)==prior["unknown_demand_unit_time"])
    check(known+unknown==r["window"][1]-r["window"][0])
    opts={x["schedule_ordinal"]:x["values"] for x in cq["choices"]}
    options=[opts.get(i,[s["min_capacity"]]) for i,s in enumerate(ss)]
    patterns=Counter();global_counts=Counter();cases=[];seen=0
    for v in itertools.product(*options):
        seen+=1
        if not feasible(v,ss,cq["rules"]):continue
        local=[[0,0,0,0] for _ in ss];states=[]
        for a,b,i,load in cells:
            if i is None:states.append("unknown");continue
            duration=b-a;cap=v[i];over=load>cap
            states.append("overload" if over else "known_nonoverload")
            local[i][0]+=duration*over
            local[i][1]+=duration*max(0,load-cap);local[i][2]+=duration*max(0,cap-load);local[i][3]+=duration*cap
        for j,vals in enumerate(local):
            check(sum((b-a)*l for a,b,i,l in cells if i==j)+vals[2]==vals[3]+vals[1])
        glob=tuple(sum(v[j] for v in local) for j in range(4)) if known else (None,)*4
        runs=run_geometry(cells,states)
        if known:check(sum(b-a for a,b,_,_ in runs)==glob[0])
        else:check(not runs)
        patterns[runs,glob]+=1;global_counts[glob]+=1
        cases.append((tuple(tuple(v) for v in local),glob,states))
    n=len(cases)
    exp={mkey(x["metrics"]):x["combination_count"] for x in c["joint_attainable"]}
    check(len(exp)==len(c["joint_attainable"]) and global_counts==exp)
    check(n==prior["feasible_combination_count"]==c["feasible_combination_count"]==c["fixed_replay_count"] and seen==prior["candidate_combination_count"]==c["candidate_combination_count"] and seen-n==c["rejected_combination_count"])
    check(len(prior["spans"])==len(ss))
    for i,p in enumerate(prior["spans"]):
        check(p["schedule_ordinal"]==i and p["start"]==ss[i]["start"] and p["end"]==ss[i]["end"])
        if not n:check(p["exposure"] is None and p["metric_bounds"] is None and p["overload_event_count"] is None);continue
        vals=[x[0][i] for x in cases]
        count=sum(v[0]>0 for v in vals)
        check(p["overload_event_count"]==count and p["no_overload_event_count"]==n-count and p["metric_bounds"]==mbounds(vals))
        guar=poss=0
        for j,(a,b,idx,l) in enumerate(cells):
            if idx==i:
                flags=[entry[2][j]=="overload" for entry in cases];guar+=(b-a)*all(flags);poss+=(b-a)*any(flags)
        check(p["exposure"]==dict(guaranteed_duration=guar,possible_only_duration=poss-guar,never_duration=p["duration"]-poss,possible_duration=poss))
    for support in prior["nominated_support"]:
        i=support["schedule_ordinal"];joint=Counter((ls[i],g) for ls,g,_ in cases)
        expected={(mkey(row["local_metrics"]),mkey(row["global_metrics"])):row["combination_count"] for row in support["joint_local_global"]}
        check(joint==expected and len(expected)==len(support["joint_local_global"]))
    for pair in prior["pair_events"]:
        i,j=pair["ordinals"]
        if not n:check(pair["counts"] is None);continue
        counts=dict(both=0,first_only=0,second_only=0,neither=0)
        for local,g,_ in cases:
            l,h=local[i][0]>0,local[j][0]>0
            counts["both" if l and h else "first_only" if l else "second_only" if h else "neither"]+=1
        check(counts==pair["counts"])
    out=[];summary=Counter()
    # Sorted exact geometry and global tuple, never output capacity choice.
    for (runs,g),count in sorted(patterns.items()):
        rc=len(runs) if known else None
        longest=max((b-a for a,b,_,_ in runs),default=0) if known else None
        first=runs[0][0] if runs else None;last=runs[-1][1] if runs else None
        row=dict(runs=[dict(start=a,end=b,duration=b-a,left_barrier=l,right_barrier=r) for a,b,l,r in runs],
                 run_count=rc,longest_run_duration=longest,first_known_onset=first,last_known_end=last,
                 global_metrics=metrics(g),combination_count=count)
        out.append(row);summary[(rc,longest,first,last,g)]+=count
    joint=[]
    for (rc,longest,first,last,g),count in sorted(summary.items(),key=lambda z:canon(z[0])):
        joint.append(dict(run_count=rc,longest_run_duration=longest,first_known_onset=first,last_known_end=last,global_metrics=metrics(g),combination_count=count))
    check(sum(x["combination_count"] for x in out)==sum(x["combination_count"] for x in joint)==n)
    def bounds(k):
        if not n or not known:return None
        vals=[x[k] for x in out];return dict(min=min(vals),max=max(vals))
    result=dict(schema="pocket.lattice.l09.coupled_overload_runs.v1",
                scope="Declared finite scenarios and contiguous known-overload geometry only. Unknown/window boundaries do not prove real onset, recovery or outage. Counts are not probabilities, no capacity choice, allocation or dispatch.",
                reviewed_d_sha256=D_PIN,reviewed_c_sha256=C_PIN,reviewed_a_sha256=A_PIN,reviewed_root_sha256=ROOT_PIN,
                local_receipt_sha256=req["local_receipt_sha256"],coupled_receipt_sha256=digest(c),
                units=c["units"],window=r["window"],known_duration=known,unknown_duration=unknown,
                known_demand_unit_time=str(kd),unknown_demand_unit_time=str(ud),candidate_combination_count=seen,
                feasible_combination_count=n,classification=c["classification"],run_patterns=out,joint_run_metrics=joint,
                run_count_bounds=bounds("run_count"),longest_run_duration_bounds=bounds("longest_run_duration"),
                c_joint_totals_verified=True,d_local_margins_verified=True,actual_capacity_measured=False,resource_allocation_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=d.c.A._pairs,parse_int=d.c.A._integer,parse_float=d.c.A._forbidden,parse_constant=d.c.A._forbidden)
        res=audit(req);sys.stdout.buffer.write(canon(res)+b"\n");return 0
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
