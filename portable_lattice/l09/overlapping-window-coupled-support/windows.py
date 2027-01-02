"""Fixed exact hypothetical threshold support over overlapping report windows."""
import hashlib,itertools,json,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l09/coupled-capacity/coupled_capacity.py",10914,"20b8d243578eb99112cb1e93441d315feb8b367ffd068549ecf49bf34e6d9713"),
("portable_lattice/l09/capacity-envelope/envelope.py",9560,"787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"),
("portable_lattice/l09/interval_ledger.py",6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"))
MAX_INPUT=528384;MAX_OUTPUT=2*1048576;MAX_C_INPUT=524288;MAX_C_OUTPUT=262144
METRICS=("overload_duration","deficit_unit_time","unused_unit_time","capacity_unit_time")
def need(x):
    if not x:raise ValueError("INVALID_WINDOW_SUPPORT")
def exact(x,keys):need(type(x)is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def unique(pairs):
    obj={}
    for k,v in pairs:need(k not in obj);obj[k]=v
    return obj
def integer(t):
    need(re.fullmatch(r"0|-?[1-9][0-9]{0,9}",t) is not None);v=int(t);need(-2147483648<=v<=4294967295);return v
def bad(_):raise ValueError("INVALID_NUMBER")
def dec(t):need(type(t)is str and re.fullmatch(r"0|[1-9][0-9]{0,39}",t) is not None);return int(t)
def check_pins():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;need(not p.is_symlink() and not p.parent.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        need(len(b)==n and sha(b)==h);held.append((rel,b))
    return held
def actual(q,pin):
    need(type(pin)is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
    raw=canon(q);need(len(raw)<=MAX_C_INPUT);held=check_pins()
    with tempfile.TemporaryDirectory(prefix="l09-reviewed-window-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        r=subprocess.run([sys.executable,"-I","-B",str(root/PINS[0][0])],input=raw,capture_output=True,cwd=td,timeout=120,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"})
        need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_C_OUTPUT)
        a=json.loads(r.stdout);need(canon(a)+b"\n"==r.stdout and digest(a)==pin)
        need(a["schema"]=="pocket.lattice.l09.coupled_capacity.v1" and a["input_sha256"]==digest(q) and a["binding_sha256"]==q["binding_sha256"] and a["receipt_sha256"]==q["receipt_sha256"] and a["units"]==q["units"])
        need(a["actual_capacity_measured"] is False and a["resource_allocation_performed"] is False)
    return a
def validate(x):
    exact(x,("coupled_request","coupled_receipt_sha256","windows"));q=x["coupled_request"];ws=x["windows"]
    need(type(ws)is list and 1<=len(ws)<=6)
    r=q["request"];lo,hi=r["window"]
    for w in ws:
        exact(w,("start","end","overload_min","overload_max","deficit_min","deficit_max"))
        need(type(w["start"])is int and type(w["end"])is int and -2147483648<=lo<=w["start"]<w["end"]<=hi<=2147483647)
        need(type(w["overload_min"])is int and type(w["overload_max"])is int and 0<=w["overload_min"]<=w["overload_max"]<=4294967295)
        need(dec(w["deficit_min"])<=dec(w["deficit_max"]))
    return q,ws
def cells(r,ws):
    lo,hi=r["window"];pts={lo,hi};ss=r["schedule"];ds=r["intervals"]
    for z in ds:
        a,b=max(lo,z["start"]),min(hi,z["end"])
        if a<b:pts.update((a,b))
    for z in ss:pts.update((z["start"],z["end"]))
    for w in ws:pts.update((w["start"],w["end"]))
    ordered=sorted(pts);out=[];geometry={};per=[[0,0,0,0] for _ in ws]
    for a,b in zip(ordered,ordered[1:]):
        load=sum(z["weight"] for z in ds if z["start"]<=a<z["end"])
        idx=next((i for i,z in enumerate(ss) if z["start"]<=a<z["end"]),None)
        mask=sum(1<<i for i,w in enumerate(ws) if w["start"]<=a<w["end"]);d=b-a
        out.append((d,load,idx,mask))
        g=geometry.setdefault(mask,[0,0,0,0]);off=0 if idx is not None else 2;g[off]+=d;g[off+1]+=d*load
        for i,p in enumerate(per):
            if mask&(1<<i):p[off]+=d;p[off+1]+=d*load
    need(len(out)<=512 and sum(x[0]+x[2] for x in geometry.values())==hi-lo)
    for i,p in enumerate(per):need(p[0]+p[2]==ws[i]["end"]-ws[i]["start"] and p==[sum(x[j] for m,x in geometry.items() if m&(1<<i)) for j in range(4)])
    return out,geometry,per
def qualifies(cap,ss,rules):
    for z in rules:
        ids=z["ordinals"]
        if z["kind"]=="equal":
            if len({cap[i] for i in ids})!=1:return False
        else:
            v=sum(cap[i]*(ss[i]["end"]-ss[i]["start"]) for i in ids)
            if not dec(z["min_unit_time"])<=v<=dec(z["max_unit_time"]):return False
    return True
def coverage(v):
    return dict(known_duration=v[0],known_demand_unit_time=str(v[1]),unknown_duration=v[2],unknown_demand_unit_time=str(v[3]))
def audit(x):
    q,ws=validate(x);a=actual(q,x["coupled_receipt_sha256"]);r=q["request"];ss=r["schedule"]
    ce,geometry,per=cells(r,ws);total=[sum(v[i] for v in geometry.values()) for i in range(4)]
    need(coverage(total)=={k:a[k] for k in coverage(total)} and a["window"]==r["window"])
    choices={c["schedule_ordinal"]:c["values"] for c in q["choices"]};options=[choices.get(i,[s["min_capacity"]]) for i,s in enumerate(ss)]
    patterns=Counter();counts=Counter();vectors=[[] for _ in ws];seen=n=0
    for cap in itertools.product(*options):
        seen+=1;need(seen<=64)
        if not qualifies(cap,ss,q["rules"]):continue
        n+=1;gl=[0,0,0,0];locals_=[[0,0] for _ in ws]
        for d,load,i,mask in ce:
            if i is None:continue
            c=cap[i];vals=(d*(load>c),d*max(0,load-c),d*max(0,c-load),d*c)
            gl=[x+y for x,y in zip(gl,vals)]
            for j in range(len(ws)):
                if mask&(1<<j):
                    locals_[j][0]+=vals[0];locals_[j][1]+=vals[1]
        need(total[1]+gl[2]==gl[3]+gl[1])
        counts[tuple(gl) if total[0] else (None,)*4]+=1
        states=[]
        for j,(w,v,p) in enumerate(zip(ws,locals_,per)):
            if p[2]:states.append("withheld");continue
            need(0<=v[0]<=p[0] and 0<=v[1]<=p[1])
            vectors[j].append(tuple(v));states.append("pass" if w["overload_min"]<=v[0]<=w["overload_max"] and dec(w["deficit_min"])<=v[1]<=dec(w["deficit_max"]) else "fail")
        patterns[tuple(states)]+=1
    expected={tuple(None if z["metrics"][k] is None else int(z["metrics"][k]) for k in METRICS):z["combination_count"] for z in a["joint_attainable"]}
    need(len(expected)==len(a["joint_attainable"]) and counts==expected)
    need(seen==a["candidate_combination_count"] and n==a["feasible_combination_count"]==a["fixed_replay_count"] and seen-n==a["rejected_combination_count"] and sum(patterns.values())==n and a["classification"]==("feasible" if n else "infeasible"))
    windows=[]
    for i,(w,p,vs) in enumerate(zip(ws,per,vectors)):
        status="infeasible" if not n else "withheld" if p[2] else "available"
        bounds=passes=fails=None
        if status=="available":
            need(len(vs)==n)
            bounds=dict(overload_duration=dict(min=min(v[0] for v in vs),max=max(v[0] for v in vs)),deficit_unit_time=dict(min=str(min(v[1] for v in vs)),max=str(max(v[1] for v in vs))))
            passes=sum(c for s,c in patterns.items() if s[i]=="pass");fails=sum(c for s,c in patterns.items() if s[i]=="fail")
            need(passes+fails==n and passes==sum(w["overload_min"]<=v[0]<=w["overload_max"] and dec(w["deficit_min"])<=v[1]<=dec(w["deficit_max"]) for v in vs))
        else:need(not vs)
        windows.append(dict(window_index=i,start=w["start"],end=w["end"],status=status,coverage_withheld=bool(p[2]),**coverage(p),bounds=bounds,pass_count=passes,fail_count=fails))
    allpass=None
    if not n:status="infeasible"
    elif any(p[2] for p in per):status="withheld"
    else:
        allpass=patterns[("pass",)*len(ws)];status="guaranteed" if allpass==n else "possible" if allpass else "never"
    geo=[dict(mask=m,**coverage(v)) for m,v in sorted(geometry.items())]
    return dict(schema="pocket.lattice.l09.overlapping_window_coupled_support.v1",input_sha256=digest(x),coupled_request_sha256=a["input_sha256"],coupled_receipt_sha256=x["coupled_receipt_sha256"],units=a["units"],global_window=r["window"],global_coverage=coverage(total),candidate_combination_count=seen,feasible_combination_count=n,rejected_combination_count=seen-n,global_joint_count_parity=True,
      membership_geometry=geo,windows=windows,patterns=[dict(states=list(s),combination_count=c) for s,c in sorted(patterns.items()) if c],joint_status=status,all_windows_pass_count=allpass,scope="Exact caller-declared finite hypothetical scenarios; overlapping window membership mask partitions coordinates once; threshold patterns are joint mathematical support, not observed frequency. Unknown whole-window coverage withheld.",actual_capacity_measured=False,resource_allocation_performed=False,scenario_selected=False,probability_estimated=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        x=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=bad,parse_constant=bad);need(len(canon(x))<=MAX_INPUT)
        out=canon(audit(x))+b"\n";need(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        sys.stderr.buffer.write(b'{"error":"INVALID_WINDOW_SUPPORT_OR_PIN"}\n');return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
