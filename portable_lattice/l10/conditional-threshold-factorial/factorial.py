"""Exact anonymous 2x2 threshold/window sensitivity over one hypothetical model."""
import hashlib,itertools,json,operator,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l10/conditional-rate-support/conditional_support.py",9588,"cce72e6feb7c4c9ca2db5a466c5ca50d4fbb6c350e2a2c6f73915d0c1844a09f"),
("portable_lattice/l10/eligibility-count-profile/profile.py",9012,"b5dd6addefe0d419b379c92e7f0bea6ebf10ab367919ad627e1188143f6e0783"),
("portable_lattice/l10/one-bit-sensitivity/sensitivity.py",12398,"ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c"),
("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"))
MAX_G=1048576+2048
MAX_WIRE=4*MAX_G+1024
MAX_OUTPUT=1048576
ORDER=("shared","before_occurrence","after_occurrence")
COORDS=("before_rate","after_rate","change")
STATES=("outside","undefined","pass","fail")
OPS={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
METRICS={"eligible_complete":(False,False),"invited_eligible_complete":(True,False),"eligible_nonexcluded_recorded_response":(False,True),"invited_eligible_nonexcluded_recorded_response":(True,True)}
def need(v):
    if not v:raise ValueError("INVALID_FACTORIAL")
def exact(v,ks):need(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(pairs):
    out={}
    for k,v in pairs:need(k not in out);out[k]=v
    return out
def integer(token):need(token in tuple(str(i) for i in range(13)));return int(token)
def bad(_):raise ValueError("INVALID_NUMBER")
def decode(raw):return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def validate(q):
    exact(q,("cells",));cells=q["cells"];need(type(cells) is list and len(cells)==4)
    models=[];names=[];windows=[];profiles=[];thresholds=[]
    for cell in cells:
        exact(cell,("request","stdout_sha256"));pin=cell["stdout_sha256"];need(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
        g=cell["request"];exact(g,("profile_request","profile_stdout_sha256","eligibility_count_intervals"))
        f=g["profile_request"];exact(f,("joint_request","joint_stdout_sha256"))
        c=f["joint_request"];exact(c,("coupled_request","metrics"))
        m=c["metrics"];need(type(m) is list and len(m)==2)
        for x in m:exact(x,("metric","constraints","receipt_sha256"))
        nm=[x["metric"] for x in m];need(len(set(nm))==2 and all(x in METRICS for x in nm))
        limits=g["eligibility_count_intervals"];need(type(limits) is list and len(limits)==3)
        for x in limits:
            exact(x,("minimum","maximum"));need(type(x["minimum"]) is int and type(x["maximum"]) is int and 0<=x["minimum"]<=x["maximum"]<=12)
        models.append(canon(c["coupled_request"]));names.append(nm);windows.append(canon(limits))
        profiles.append((canon(f),g["profile_stdout_sha256"]))
        thresholds.append(canon([x["constraints"] for x in m]))
    need(all(x==models[0] for x in models) and all(x==names[0] for x in names))
    need(profiles[0]==profiles[2] and profiles[1]==profiles[3])
    need(thresholds[0]==thresholds[2] and thresholds[1]==thresholds[3] and thresholds[0]!=thresholds[1])
    need(windows[0]==windows[1] and windows[2]==windows[3] and windows[0]!=windows[2])
    return cells,names[0]
def actual(cells):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;need(not p.is_symlink() and not p.parent.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        need(len(b)==n and sha(b)==h);held.append((rel,b))
    out=[]
    with tempfile.TemporaryDirectory(prefix="l10-reviewed-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        for cell in cells:
            raw=canon(cell["request"]);need(len(raw)<=MAX_G)
            r=subprocess.run([sys.executable,"-I","-B",str(root/PINS[0][0])],input=raw,capture_output=True,cwd=td,timeout=120,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"})
            need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==cell["stdout_sha256"])
            a=json.loads(r.stdout);need(canon(a)+b"\n"==r.stdout);out.append(a)
    return out
def subsets(group):
    ids=sorted(group)
    return [frozenset(s) for n in range(len(ids)+1) for s in itertools.combinations(ids,n)]
def acc():
    return dict(joint=Counter(),strata=set(),coords=[[[] for _ in COORDS] for _ in range(2)],pairs=set())
def summarize(a,names,full):
    j=a["joint"];n=sum(j.values());jd=j["pass"]+j["fail"];ju=j["undefined"]
    ms=[]
    for i,name in enumerate(names):
        row={}
        for k,coord in enumerate(COORDS):
            v=a["coords"][i][k]
            row[coord]=dict(defined_assignment_count=len(v),undefined_assignment_count=n-len(v),distinct_defined_values=len(set(v)),minimum=str(min(v)) if v else None,maximum=str(max(v)) if v else None)
        ms.append(dict(metric=name,coordinates=row))
    p=a["pairs"];marg=[len({x[i] for x in p}) for i in range(2)];cart=marg[0]*marg[1]
    need(len(p)<=jd and bool(p)==bool(jd))
    return dict(full_assignment_count=full,conditional_assignment_count=n,conditional_stratum_count=len(a["strata"]),conditional_joint_counts={k:j[k] for k in ("pass","fail","undefined")},joint_defined_assignment_count=jd,joint_undefined_assignment_count=ju,
      status="empty_condition" if not n else "joint_undefined_only" if not jd else "partial_joint_defined" if ju else "joint_defined",
      metric_support=ms,joint_change_support=dict(distinct_joint_tuples=len(p),joint_defined_marginal_support_counts=marg,marginal_cartesian_tuple_count=cart,unattainable_cartesian_tuple_count=cart-len(p)))
def compute(cells,names):
    cs=[x["request"]["profile_request"]["joint_request"] for x in cells]
    model=cs[0]["coupled_request"];shared=set(model["shared_unknown_ids"])
    ksets=[];unknown=[];inv=[];complete=[];recorded=[]
    for wave in model["waves"]:
        rows=wave["records"]
        ksets.append({r["id"] for r in rows if r["eligibility"]=="eligible"})
        unknown.append({r["id"] for r in rows if r["eligibility"]=="unknown"})
        inv.append({r["id"] for r in rows if r["invited"]})
        complete.append({r["id"] for r in rows if r["invited"] and r["response_status"]=="complete"})
        recorded.append({r["id"] for r in rows if r["invited"] and r["response_status"] in ("complete","partial")})
    need(shared<=unknown[0] and shared<=unknown[1]);groups=(shared,unknown[0]-shared,unknown[1]-shared);nvars=sum(map(len,groups));need(nvars<=12)
    allcount=1<<nvars;hist=Counter();parts=[acc() for _ in range(4)]
    for s,a,b in itertools.product(*(subsets(x) for x in groups)):
        k=(len(s),len(a),len(b));eligible=(ksets[0]|s|a,ksets[1]|s|b)
        rates=[]
        for name in names:
            invited_only,partial=METRICS[name];num=recorded if partial else complete
            r=[]
            for w,e in enumerate(eligible):
                den=e&inv[w] if invited_only else e
                r.append(Fraction(len(den&num[w]),len(den)) if den else None)
            r.append(r[1]-r[0] if None not in r else None);rates.append(r)
        state=[]
        for i,c in enumerate(cells):
            limits=c["request"]["eligibility_count_intervals"]
            if not all(x["minimum"]<=n<=x["maximum"] for x,n in zip(limits,k)):
                state.append("outside");continue
            flags=[]
            for m,r in zip(cs[i]["metrics"],rates):
                if r[2] is None:flags.append(None)
                else:
                    values=dict(zip(COORDS,r));flags.append(all(OPS[t["op"]](values[t["target"]],Fraction(t["value"])) for t in m["constraints"]))
            label="undefined" if None in flags else "pass" if all(flags) else "fail"
            state.append(label);p=parts[i];p["joint"][label]+=1;p["strata"].add(k)
            for j,row in enumerate(rates):
                for l,x in enumerate(row):
                    if x is not None:p["coords"][j][l].append(x)
            if label!="undefined":p["pairs"].add((rates[0][2],rates[1][2]))
        hist[tuple(state)]+=1
    need(sum(hist.values())==allcount and len(hist)<=256)
    return hist,[summarize(p,names,allcount) for p in parts],allcount
def threshold_turnover(hist,i,j):
    out=Counter()
    for s,n in hist.items():
        a,b=s[i],s[j]
        need((a=="outside")== (b=="outside"))
        if a=="outside":continue
        if a=="undefined" or b=="undefined":need(a==b);out["undefined"]+=n
        else:
            out[{("pass","pass"):"both_pass",("fail","fail"):"both_fail",("pass","fail"):"pass_loss",("fail","pass"):"pass_gain"}[(a,b)]]+=n
    return {k:out[k] for k in ("pass_gain","pass_loss","both_pass","both_fail","undefined")}
def window_turnover(hist,i,j):
    out=Counter()
    for s,n in hist.items():
        a,b=s[i],s[j]
        if a==b=="outside":out["outside_both"]+=n
        elif a=="outside":out["enter_"+b]+=n
        elif b=="outside":out["leave_"+a]+=n
        else:need(a==b);out["common_"+a]+=n
    return {k:out[k] for k in ("outside_both","enter_pass","enter_fail","enter_undefined","leave_pass","leave_fail","leave_undefined","common_pass","common_fail","common_undefined")}
def audit(q):
    cells,names=validate(q);observed=actual(cells);hist,summaries,full=compute(cells,names)
    reports=[]
    for i,(s,o,c) in enumerate(zip(summaries,observed,cells)):
        g=c["request"];need(o["schema"]=="pocket.lattice.l10.conditional_rate_support.v1" and o["request_sha256"]==sha(canon(g)) and o["profile_stdout_sha256"]==g["profile_stdout_sha256"] and o["eligibility_count_intervals"]==g["eligibility_count_intervals"] and o["eligibility_count_order"]==list(ORDER))
        need(all(o[k] is False for k in ("actual_eligibility_inferred","assignment_selected","probability_estimated","population_inference_verified")))
        need(all(o[k]==v for k,v in s.items()))
        margin=Counter()
        for pattern,n in hist.items():margin[pattern[i]]+=n
        need(margin["outside"]==full-s["conditional_assignment_count"] and all(margin[k]==v for k,v in s["conditional_joint_counts"].items()))
        reports.append({"g_stdout_sha256":c["stdout_sha256"],"g_request_sha256":o["request_sha256"],"window":i//2,"threshold":i%2,"status":s["status"],"assignment_count":s["conditional_assignment_count"],"joint_counts":s["conditional_joint_counts"],"outside_count":margin["outside"],"distinct_defined_change_pairs":s["joint_change_support"]["distinct_joint_tuples"]})
    t=[threshold_turnover(hist,0,1),threshold_turnover(hist,2,3)]
    w=[window_turnover(hist,0,2),window_turnover(hist,1,3)]
    overlap=Counter()
    for s,n in hist.items():
        a,b=s[0]!="outside",s[2]!="outside"
        overlap["common" if a and b else "window0_only" if a else "window1_only" if b else "neither"]+=n
    overlap={k:overlap[k] for k in ("common","window0_only","window1_only","neither")}
    counts=[r["joint_counts"]["pass"] for r in reports];a,b,c,d=counts
    need(b-a==t[0]["pass_gain"]-t[0]["pass_loss"] and d-c==t[1]["pass_gain"]-t[1]["pass_loss"])
    need(c-a==w[0]["enter_pass"]-w[0]["leave_pass"] and d-b==w[1]["enter_pass"]-w[1]["leave_pass"])
    for v in w:need(sum(v.values())==full and sum(v["common_"+k] for k in STATES[1:])==overlap["common"])
    return dict(schema="pocket.lattice.l10.conditional_threshold_factorial.v1",input_sha256=sha(canon(q)),metric_order=names,cell_order=["window0_threshold0","window0_threshold1","window1_threshold0","window1_threshold1"],cells=reports,full_assignment_count=full,
      patterns=[dict(states=list(s),count=n) for s,n in sorted(hist.items())],window_assignment_overlap=overlap,threshold_turnover=t,window_turnover=w,
      pass_counts=counts,threshold_effects=[b-a,d-c],window_effects=[c-a,d-b],pass_count_contrast=d-c-b+a,
      scope="Exact descriptive count contrasts of hypothetical cases under caller explicit windows and threshold contracts; support/denominator may differ, not normalized or causal.",
      actual_eligibility_inferred=False,assignment_selected=False,probability_estimated=False,population_inference_verified=False,rate_values_disclosed=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);need(len(raw)<=MAX_WIRE)
        v=decode(raw);need(len(canon(v))<=MAX_WIRE);out=canon(audit(v))+b"\n";need(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        sys.stderr.buffer.write(b'{"error":"INVALID_FACTORIAL_OR_PIN"}\n');return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
