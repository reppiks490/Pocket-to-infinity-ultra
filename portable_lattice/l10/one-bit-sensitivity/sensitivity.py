"""Exact anonymous one-bit sensitivity on one fixed hypothetical eligibility space."""
import hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=1048576+1024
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
    if not x:raise Refused("INVALID_ONE_BIT_SENSITIVITY")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def number(_):raise Refused("INVALID_ONE_BIT_SENSITIVITY")
def checked():
    files=[]
    for rel,size,d in PINS:
        try:
            p=ROOT/rel
            if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
            with p.open("rb") as f:b=f.read(size+1)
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
    shared=set(spec["shared_unknown_ids"]);index={};wave=[];kinds=[]
    for j,w in enumerate(spec["waves"]):
        fixed=[];uncertain=[]
        for row in w["records"]:
            if row["eligibility"]=="eligible":fixed.append(row)
            elif row["eligibility"]=="unknown":
                key=("shared",row["id"]) if row["id"] in shared else (j,row["id"])
                if key not in index:
                    index[key]=len(index);kinds.append(key[0] if key[0]=="shared" else "occurrence")
                uncertain.append((index[key],row))
        wave.append((fixed,uncertain))
    require(len(index)<=MAX_VARIABLES)
    def count(rows,metric):
        denominator=[r for r in rows if not metric.startswith("invited_") or r["invited"]]
        numerator=[r for r in denominator if r["invited"] and
                  (r["response_status"]=="complete" or ("nonexcluded" in metric and r["response_status"]=="partial"))]
        return len(numerator),len(denominator)
    fixed_counts=[[count(fixed,n) for fixed,_ in wave] for n in names]
    hist=Counter();vectors=[]
    for bits in range(1<<len(index)):
        chosen=[[row for i,row in uncertain if bits&(1<<i)] for _,uncertain in wave]
        vector=[]
        for j,n in enumerate(names):
            for k,rows in enumerate(chosen):
                d=count(rows,n);vector.extend(a+b for a,b in zip(fixed_counts[j][k],d))
        hist[tuple(vector)]+=1;vectors.append(tuple(vector))
    require(sum(hist.values())==1<<len(index))
    return hist,vectors,kinds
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

LABELS=("pass","fail","undefined")
DIRECTIONS=("increase","decrease","equal","both_undefined","from_undefined","to_undefined")
RATE_ORDER=("before_rate","after_rate","change")
def label(x):return "undefined" if x is None else "pass" if x is True else "fail"
def direction(a,b):
    if a is None:return "both_undefined" if b is None else "from_undefined"
    if b is None:return "to_undefined"
    a=Fraction(a);b=Fraction(b)
    return "increase" if b>a else "decrease" if b<a else "equal"

def matrix():return {a:{b:0 for b in LABELS} for a in LABELS}
def bucket(metrics):
    return dict(edge_count=0,joint_transition=matrix(),per_metric=[
        dict(metric=m["metric"],group_transition=matrix(),
             constraint_transitions=[matrix() for _ in m["constraints"]],
             rate_directions={n:{v:0 for v in DIRECTIONS} for n in RATE_ORDER})
        for m in metrics])
def increment(out,a,b):
    ra,ga,ia,ja=a;rb,gb,ib,jb=b
    out["edge_count"]+=1;out["joint_transition"][label(ja)][label(jb)]+=1
    for j,row in enumerate(out["per_metric"]):
        row["group_transition"][label(ga[j])][label(gb[j])]+=1
        for h,m in enumerate(row["constraint_transitions"]):m[label(ia[j][h])][label(ib[j][h])]+=1
        for h,n in enumerate(RATE_ORDER):row["rate_directions"][n][direction(ra[j][h],rb[j][h])]+=1

def validate_bucket(out):
    n=out["edge_count"]
    def check(m):require(sum(v for row in m.values() for v in row.values())==n)
    check(out["joint_transition"])
    for p in out["per_metric"]:
        check(p["group_transition"])
        for m in p["constraint_transitions"]:check(m)
        for v in p["rate_directions"].values():require(sum(v.values())==n)

def parity(a,b,c):
    # Every numeric leaf in totals must equal the two disjoint kinds.
    if type(a) is int:require(a==b+c)
    elif type(a) is dict:
        require(a.keys()==b.keys()==c.keys())
        for k in a:parity(a[k],b[k],c[k])
    elif type(a) is list:
        require(len(a)==len(b)==len(c))
        for x,y,z in zip(a,b,c):parity(x,y,z)
    else:require(a==b==c)

def audit(q):
    require(type(q) is dict and set(q)=={"joint_request","joint_stdout_sha256"} and len(canon(q))<=MAX_INPUT)
    c=q["joint_request"];require(type(c) is dict and set(c)=={"coupled_request","metrics"} and len(canon(c))<=1048576 and type(c["metrics"]) is list and len(c["metrics"])==2)
    names=[m["metric"] for m in c["metrics"]];require(len(set(names))==2)
    files=checked()
    with tempfile.TemporaryDirectory(prefix="l10-one-bit-sensitivity-") as tmp:
        root=Path(tmp)
        for f,b in files:
            p=root/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        actual=produce(root,c,q["joint_stdout_sha256"])
    hist,vectors,kinds=direct_vectors(c["coupled_request"],names)
    satisfying,defined=verify_report(actual,c,hist)
    n=len(kinds);total=1<<n;require(len(vectors)==total==actual["assignment_count"])
    cases=[flags(v,c["metrics"]) for v in vectors]
    out=bucket(c["metrics"]);by={kind:bucket(c["metrics"]) for kind in ("shared","occurrence")}
    for i,kind in enumerate(kinds):
        bit=1<<i
        for mask in range(total):
            if mask&bit:continue
            a,b=cases[mask],cases[mask|bit];increment(out,a,b);increment(by[kind],a,b)
    per_bit=total//2 if n else 0
    require(out["edge_count"]==n*per_bit<=24576)
    for kind,row in by.items():require(row["edge_count"]==kinds.count(kind)*per_bit);validate_bucket(row)
    validate_bucket(out);parity(out,by["shared"],by["occurrence"])
    return dict(schema="pocket.lattice.l10.one_bit_sensitivity.v1",request_sha256=sha(canon(q)),joint_stdout_sha256=q["joint_stdout_sha256"],
        coupled_request_sha256=actual["coupled_request_sha256"],reviewed_a_receipt_sha256=actual["reviewed_a_receipt_sha256"],
        scope="Exact anonymous directed one-variable hypothetical eligibility changes on one fixed explicit model. No actual eligibility, assignment, individual ranking, likelihood, recommendations, population inference or source completeness.",
        metric_order=names,variable_count=n,shared_variable_count=kinds.count("shared"),occurrence_variable_count=kinds.count("occurrence"),
        assignment_count=total,defined_assignment_count=defined,joint_satisfying_assignment_count=satisfying,
        all_edges=out,by_variable_kind=by,actual_eligibility_inferred=False,source_completeness_verified=False,assignment_selected=False)

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canon(audit(q))+b"\n";require(len(out)<=MAX_OUTPUT)
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_ONE_BIT_SENSITIVITY"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
