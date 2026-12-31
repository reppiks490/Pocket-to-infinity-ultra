"""Exact local exposure of known declared capacity spans under finite global coupling."""
import hashlib,itertools,json,sys,types
from collections import Counter
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
C_PIN="20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713"
A_PIN="787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"
ROOT_PIN="8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"
MAX_INPUT=524288
MAX_OUTPUT=2*1024*1024
MAX_NOMINATIONS=8
METRICS=("overload_duration","deficit_unit_time","unused_unit_time","capacity_unit_time")
def pin(p,length,sha):
    with p.open("rb") as f:b=f.read(length+1)
    if len(b)!=length or hashlib.sha256(b).hexdigest()!=sha:raise ValueError()
    return b
c_path=BASE/"coupled-capacity"/"coupled_capacity.py"
try:
    root=pin(BASE/"interval_ledger.py",6380,ROOT_PIN)
    a=pin(BASE/"capacity-envelope"/"envelope.py",9560,A_PIN)
    b=pin(c_path,10914,C_PIN)
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
c=types.ModuleType("reviewed_coupled_capacity");c.__file__=str(c_path)
exec(compile(b,str(c_path),"exec",dont_inherit=True),c.__dict__)
del root,a,b
def check(x):
    if not x:raise ValueError("INVALID_INPUT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def metrics(values):return {k:None if v is None else str(v) for k,v in zip(METRICS,values)}
def tuple_key(v):return tuple(None if v[k] is None else int(v[k]) for k in METRICS)
def metric_bounds(vs):
    return {k:dict(min=str(min(v[j] for v in vs)),max=str(max(v[j] for v in vs))) for j,k in enumerate(METRICS)}
def cells(r):
    lo,hi=r["window"];pts={lo,hi};ss=r["schedule"];ds=r["intervals"]
    for z in ds:
        l,h=max(lo,z["start"]),min(hi,z["end"])
        if l<h:pts.update((l,h))
    for z in ss:pts.update((z["start"],z["end"]))
    ordered=sorted(pts);local=[[] for _ in ss];unknown_d=unknown_load=0
    for l,h in zip(ordered,ordered[1:]):
        load=sum(z["weight"] for z in ds if z["start"]<=l<z["end"])
        ordinal=next((i for i,z in enumerate(ss) if z["start"]<=l<z["end"]),None)
        if ordinal is None:unknown_d+=h-l;unknown_load+=(h-l)*load
        else:local[ordinal].append((h-l,load))
    for i,z in enumerate(ss):check(sum(d for d,_ in local[i])==z["end"]-z["start"])
    return local,unknown_d,unknown_load
def qualifies(vals,ss,rules):
    # C validates shape/domain first; independently evaluate the explicit finite
    # equality and inclusive length-weighted integer budget conjunction here.
    for rule in rules:
        ids=rule["ordinals"]
        if rule["kind"]=="equal":
            if any(vals[i]!=vals[ids[0]] for i in ids[1:]):return False
        else:
            cost=sum(vals[i]*(ss[i]["end"]-ss[i]["start"]) for i in ids)
            if not int(rule["min_unit_time"])<=cost<=int(rule["max_unit_time"]):return False
    return True
def local_metrics(sub,cap):
    overload=deficit=unused=capacity=0;events=[]
    for d,load in sub:
        event=load>cap;events.append(event);overload+=d*event
        deficit+=d*max(0,load-cap);unused+=d*max(0,cap-load);capacity+=d*cap
    check(sum(d*l for d,l in sub)+unused==capacity+deficit)
    return (overload,deficit,unused,capacity),events
def audit(req):
    check(type(req) is dict and set(req)=={"coupled_request","coupled_receipt_sha256","nominated_ordinals"})
    q=req["coupled_request"]
    # Actual exact C: validates request, A binding/receipt, finite domain and
    # each feasible fixed-capacity A replay. D cannot credit stale C output.
    prior=c.audit(q)
    check(type(req["coupled_receipt_sha256"]) is str and req["coupled_receipt_sha256"]==digest(prior))
    r=q["request"];ss=r["schedule"]
    nominated=req["nominated_ordinals"]
    check(type(nominated) is list and len(nominated)<=MAX_NOMINATIONS)
    check(all(type(i) is int and 0<=i<len(ss) for i in nominated) and len(nominated)==len(set(nominated)))
    nominated=sorted(nominated)
    local,unknown,unknown_load=cells(r)
    known=sum(d for ls in local for d,_ in ls)
    check(known==prior["known_duration"] and unknown==prior["unknown_duration"] and known+unknown==r["window"][1]-r["window"][0])
    check(str(unknown_load)==prior["unknown_demand_unit_time"])
    check(str(sum(d*l for ls in local for d,l in ls))==prior["known_demand_unit_time"])
    # Independent finite enumeration, not C's enumeration helpers or ordering.
    choices={x["schedule_ordinal"]:x["values"] for x in q["choices"]}
    options=[choices.get(i,[s["min_capacity"]]) for i,s in enumerate(ss)]
    cases=[];seen=0;global_counts=Counter()
    for cap in itertools.product(*options):
        seen+=1
        if not qualifies(cap,ss,q["rules"]):continue
        local_vectors=[];events=[]
        for i,v in enumerate(cap):
            m,e=local_metrics(local[i],v);local_vectors.append(m);events.append(e)
        glob=tuple(sum(v[j] for v in local_vectors) for j in range(4)) if known else (None,)*4
        cases.append((local_vectors,glob,events));global_counts[glob]+=1
    expected={tuple_key(row["metrics"]):row["combination_count"] for row in prior["joint_attainable"]}
    check(len(expected)==len(prior["joint_attainable"]) and global_counts==expected)
    n=len(cases)
    check(seen==prior["candidate_combination_count"] and n==prior["feasible_combination_count"] and seen-n==prior["rejected_combination_count"] and n==prior["fixed_replay_count"])
    spans=[]
    for i,s in enumerate(ss):
        duration=s["end"]-s["start"]
        exposure=bounds=count=None
        if n:
            ms=[x[0][i] for x in cases];es=[x[2][i] for x in cases]
            guar=poss=0
            for j,(d,_l) in enumerate(local[i]):
                event=[e[j] for e in es];guar+=d*all(event);poss+=d*any(event)
            exposure=dict(guaranteed_duration=guar,possible_only_duration=poss-guar,never_duration=duration-poss,possible_duration=poss)
            check(guar+exposure["possible_only_duration"]+exposure["never_duration"]==duration)
            bounds=metric_bounds(ms);count=sum(m[0]>0 for m in ms)
            check(int(bounds["overload_duration"]["min"])>=guar and int(bounds["overload_duration"]["max"])<=poss)
        spans.append(dict(schedule_ordinal=i,start=s["start"],end=s["end"],duration=duration,
                          demand_unit_time=str(sum(d*l for d,l in local[i])),exposure=exposure,
                          metric_bounds=bounds,overload_event_count=count,
                          no_overload_event_count=None if count is None else n-count))
    support=[]
    for i in nominated:
        joint=Counter((ls[i],g) for ls,g,_ in cases)
        check(sum(joint.values())==n)
        joint_rows=[dict(local_metrics=metrics(l),global_metrics=metrics(g),has_overload=l[0]>0,combination_count=count) for (l,g),count in sorted(joint.items())]
        projected=Counter()
        for (_l,g),count in joint.items():projected[g]+=count
        check(projected==global_counts)
        support.append(dict(schedule_ordinal=i,joint_local_global=joint_rows))
    pairs=[]
    for i,j in itertools.combinations(nominated,2):
        counts=classification=None
        if n:
            counts=dict(both=0,first_only=0,second_only=0,neither=0)
            for ls,_g,_e in cases:
                l,h=ls[i][0]>0,ls[j][0]>0
                counts["both" if l and h else "first_only" if l else "second_only" if h else "neither"]+=1
            check(sum(counts.values())==n and counts["both"]+counts["first_only"]==spans[i]["overload_event_count"] and counts["both"]+counts["second_only"]==spans[j]["overload_event_count"])
            classification=("jointly_possible" if counts["both"] else "both_possible_never_joint" if counts["first_only"] and counts["second_only"] else "only_one_possible" if counts["first_only"] or counts["second_only"] else "neither_possible")
        pairs.append(dict(ordinals=[i,j],counts=counts,classification=classification))
    poss_union=global_max=None
    if n and known:
        poss_union=sum(s["exposure"]["possible_duration"] for s in spans)
        global_max=prior["coupled_bounds"]["overload_duration"]["max"]
        check(int(global_max)<=poss_union<=known)
    res=dict(schema="pocket.lattice.l09.local_coupled_exposure.v1",
        scope="Declared finite known-span combinations only; pair event means both spans have positive overload duration in one scenario, not simultaneous temporal overlap. Counts are not probabilities; no measured capacity, allocation or recommendation.",
        reviewed_c_sha256=C_PIN,reviewed_a_sha256=A_PIN,reviewed_root_sha256=ROOT_PIN,
        coupled_receipt_sha256=digest(prior),units=prior["units"],window=r["window"],
        known_duration=known,unknown_duration=unknown,unknown_demand_unit_time=str(unknown_load),
        known_demand_unit_time=prior["known_demand_unit_time"],candidate_combination_count=seen,feasible_combination_count=n,
        classification=prior["classification"],possible_union_duration=poss_union,global_max_overload_duration=global_max,
        spans=spans,nominated_support=support,pair_events=pairs,global_joint_count_parity=True,
        actual_capacity_measured=False,resource_allocation_performed=False)
    check(len(canon(res))+1<=MAX_OUTPUT)
    return res
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=c.A._pairs,parse_int=c.A._integer,parse_float=c.A._forbidden,parse_constant=c.A._forbidden)
        res=audit(req);sys.stdout.buffer.write(canon(res)+b"\n");return 0
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
