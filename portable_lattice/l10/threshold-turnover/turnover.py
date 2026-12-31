"""Exact old/new constraint turnover on one fixed hypothetical eligibility space."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=2*1048576+1024
MAX_OUTPUT=1048576
MAX_VARIABLES=12
PINS=(
    ('portable_lattice/l10/bounds/eligibility_bounds.py',5831,'cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8'),
    ('portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py',8236,'eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b'),
    ('portable_lattice/l10/joint-feasibility/joint_feasibility.py',10217,'e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05'),
    ('portable_lattice/l10/multi-metric-joint/multi_metric.py',11602,'4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b'),
    ('portable_lattice/l10/survey_flow.py',6051,'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'),
)
ENTRY="portable_lattice/l10/multi-metric-joint/multi_metric.py"
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_THRESHOLD_TURNOVER")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def number(_):raise Refused("INVALID_THRESHOLD_TURNOVER")
def checked():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def produce(root,req,pin):
    require(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
    p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=canon(req),capture_output=True,
                     cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=90)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1048576+1 and sha(p.stdout)==pin)
    r=json.loads(p.stdout);require(p.stdout==canon(r)+b"\n")
    require(r["schema"]=="pocket.lattice.l10.multi_metric_joint.v1" and r["request_sha256"]==sha(canon(req))
            and r["actual_eligibility_inferred"] is False and r["source_completeness_verified"] is False)
    return r
def direct_vectors(spec,names):
    # Independently represent eligibility as per-wave bit masks. Explicit
    # shared IDs map onto one bit in each wave, nonshared use distinct bits.
    shared=set(spec["shared_unknown_ids"]);index={};wave=[]
    for j,w in enumerate(spec["waves"]):
        fixed=[];uncertain=[]
        for row in w["records"]:
            if row["eligibility"]=="eligible":fixed.append(row)
            elif row["eligibility"]=="unknown":
                key=("shared",row["id"]) if row["id"] in shared else (j,row["id"])
                if key not in index:index[key]=len(index)
                uncertain.append((index[key],row))
        wave.append((fixed,uncertain))
    require(len(index)<=MAX_VARIABLES)
    def count(rows,metric):
        denominator=[r for r in rows if not metric.startswith("invited_") or r["invited"]]
        numerator=[r for r in denominator if r["invited"] and
                  (r["response_status"]=="complete" or ("nonexcluded" in metric and r["response_status"]=="partial"))]
        return len(numerator),len(denominator)
    fixed_counts=[[count(fixed,n) for fixed,_ in wave] for n in names]
    hist=Counter()
    for bits in range(1<<len(index)):
        chosen=[[row for i,row in uncertain if bits&(1<<i)] for _,uncertain in wave]
        vector=[]
        for j,n in enumerate(names):
            for k,rows in enumerate(chosen):
                d=count(rows,n);vector.extend(a+b for a,b in zip(fixed_counts[j][k],d))
        hist[tuple(vector)]+=1
    require(sum(hist.values())==1<<len(index))
    return hist
def flags(vector,metrics):
    rates=[];group=[];individual=[]
    for j,m in enumerate(metrics):
        a,b,c,d=vector[4*j:4*j+4]
        x=Fraction(a,b) if b else None;y=Fraction(c,d) if d else None
        delta=y-x if x is not None and y is not None else None
        rates.append([None if z is None else str(z) for z in (x,y,delta)])
        if delta is None:
            group.append(None);individual.append([None]*len(m["constraints"]));continue
        vals={"before_rate":x,"after_rate":y,"change":delta}
        tests=[]
        for item in m["constraints"]:
            v,t=vals[item["target"]],Fraction(item["value"])
            tests.append({"<":v<t,"<=":v<=t,"==":v==t,">=":v>=t,">":v>t}[item["op"]])
        group.append(all(tests));individual.append(tests)
    return rates,group,individual,None if None in group else all(group)
def verify_report(r,req,hist):
    expected={};pattern=Counter();satisfied=defined=0
    groups=[Counter(),Counter()];indiv=[[0]*len(x["constraints"]) for x in req["metrics"]]
    for v,n in hist.items():
        rates,group,each,joint=flags(v,req["metrics"])
        expected[v]=dict(metric_wave_counts=[list(v[:4]),list(v[4:])],metric_rates=rates,assignment_count=n,
                          metric_constraint_results=each,metric_conjunction_satisfied=group,conjunction_satisfied=joint)
        pattern[tuple(v[i]>0 for i in (1,3,5,7))]+=n
        if joint is not None:defined+=n
        if joint is True:satisfied+=n
        for j,g in enumerate(group):
            if g is not None:groups[j]["defined"]+=n
            if g is True:
                groups[j]["sat"]+=n
                if joint is not None:groups[j]["all_defined_sat"]+=n
            for k,flag in enumerate(each[j]):
                if flag is True:indiv[j][k]+=n
    require(r["joint_vectors"]==[expected[v] for v in sorted(expected)])
    total=sum(hist.values());require(r["assignment_count"]==total and r["all_metrics_defined_assignment_count"]==defined
       and r["joint_satisfying_assignment_count"]==satisfied and r["undefined_assignment_count"]==total-defined
       and r["all_metrics_defined_nonsatisfying_assignment_count"]==defined-satisfied)
    require(r["undefined_patterns"]==[dict(denominator_positive=list(k),assignment_count=n) for k,n in sorted(pattern.items())])
    require(r["undefined_pattern_order"]==["metric_1_before","metric_1_after","metric_2_before","metric_2_after"])
    require(len(r["metric_results"])==2)
    for j,g in enumerate(groups):
        m=r["metric_results"][j];require(m["metric"]==req["metrics"][j]["metric"]
          and m["both_defined_assignment_count"]==g["defined"] and m["satisfying_assignment_count"]==g["sat"]
          and m["satisfying_all_metrics_defined_assignment_count"]==g["all_defined_sat"]
          and [x["satisfying_assignment_count"] for x in m["constraint_results"]]==indiv[j])
    return satisfied,defined
def audit(q):
    require(type(q) is dict and set(q)=={"old_request","new_request","old_stdout_sha256","new_stdout_sha256"} and len(canon(q))<=MAX_INPUT)
    old,new=q["old_request"],q["new_request"]
    require(all(type(x) is dict and set(x)=={"coupled_request","metrics"} and len(canon(x))<=1048576
                and type(x["metrics"]) is list and len(x["metrics"])==2 for x in (old,new)))
    require(canon(old["coupled_request"])==canon(new["coupled_request"]))
    names=[m["metric"] for m in old["metrics"]]
    require(names==[m["metric"] for m in new["metrics"]] and len(set(names))==2)
    files=checked()
    with tempfile.TemporaryDirectory(prefix="l10-threshold-turnover-") as tmp:
        root=Path(tmp)
        for f,b in files:
            p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        a=produce(root,old,q["old_stdout_sha256"]);b=produce(root,new,q["new_stdout_sha256"])
    require(a["coupled_request_sha256"]==b["coupled_request_sha256"] and a["reviewed_a_receipt_sha256"]==b["reviewed_a_receipt_sha256"])
    hist=direct_vectors(old["coupled_request"],names)
    ac,ad=verify_report(a,old,hist);bc,bd=verify_report(b,new,hist)
    require(ad==bd)
    tally=Counter()
    for v,n in hist.items():
        x=flags(v,old["metrics"])[-1];y=flags(v,new["metrics"])[-1]
        require((x is None)==(y is None));tally[x,y]+=n
    turnover=dict(neither=tally[False,False],old_only=tally[True,False],new_only=tally[False,True],both=tally[True,True],undefined=tally[None,None])
    total=sum(hist.values());require(sum(turnover.values())==total and turnover["both"]+turnover["old_only"]==ac and
       turnover["both"]+turnover["new_only"]==bc and total-turnover["undefined"]==ad)
    return dict(schema="pocket.lattice.l10.threshold_turnover.v1",request_sha256=sha(canon(q)),
      coupled_request_sha256=a["coupled_request_sha256"],reviewed_a_receipt_sha256=a["reviewed_a_receipt_sha256"],
      old_stdout_sha256=q["old_stdout_sha256"],new_stdout_sha256=q["new_stdout_sha256"],metric_order=names,
      assignment_count=total,defined_assignment_count=ad,old_satisfying_assignment_count=ac,new_satisfying_assignment_count=bc,
      turnover=turnover,equal_satisfying_counts=ac==bc,same_qualifying_set=turnover["old_only"]==turnover["new_only"]==0,
      actual_eligibility_inferred=False,source_completeness_verified=False)
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canon(audit(q))+b"\n";require(len(out)<=MAX_OUTPUT)
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_THRESHOLD_TURNOVER"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
