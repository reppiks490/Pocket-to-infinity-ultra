"""Anonymous common survey/panel hypothetical one-bit edge coupling."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
MAX_INPUT=2*1024*1024+2048
MAX_OUTPUT=1024*1024
MAX_UPSTREAM_OUTPUT=4*1024*1024
MAX_ROSTER=64
MAX_U=8
PINS=(
    ("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
    ("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
    ("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
    ("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
    ("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
    ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
    ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
    ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
    ("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"),
    ("portable_lattice/l20/compositional-acceptance-v2/slice-e2/slice_e2.py",13776,"4747673cdf21fcad3b852e02daab6e91ab5298ffea1e14a392c7367ac20d7b18"),
    ("portable_lattice/l10/one-bit-sensitivity/sensitivity.py",12398,"ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c"),
)
E2=PINS[-2][0]
SENS=PINS[-1][0]
METRICS={
    "eligible_complete":(False,{"complete"}),
    "invited_eligible_complete":(True,{"complete"}),
    "eligible_nonexcluded_recorded_response":(False,{"complete","partial"}),
    "invited_eligible_nonexcluded_recorded_response":(True,{"complete","partial"}),
}
MODE="eligible_recorded_response_as_panel_observed"
class Refused(ValueError):pass
class PinError(ValueError):pass
def need(x):
    if not x:raise Refused("INVALID_COMMON_SENSITIVITY")
def compat(x):
    if not x:raise Refused("COMPATIBILITY_GATE")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out
def number(_):raise Refused("INVALID_COMMON_SENSITIVITY")
def pinned():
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
def call(root,entry,request,expected):
    need(entry in (E2,SENS) and type(expected) is str and re.fullmatch("[0-9a-f]{64}",expected) is not None)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(request),capture_output=True,
                     cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=120)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_UPSTREAM_OUTPUT+1 and sha(p.stdout)==expected)
    r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and r["request_sha256"]==sha(canon(request)));return r

LABELS=("pass","fail","undefined")
DIRECTIONS=("increase","decrease","equal","both_undefined","from_undefined","to_undefined")
RATE_ORDER=("before_rate","after_rate","change")
def label(v):return "undefined" if v is None else "pass" if v else "fail"
def conjunction(values):return None if None in values else all(values)
def cmp(x,op,y):return {"<":x<y,"<=":x<=y,"==":x==y,">=":x>=y,">":x>y}[op]
def direction(a,b):
    if a is None:return "both_undefined" if b is None else "from_undefined"
    if b is None:return "to_undefined"
    return "increase" if b>a else "decrease" if b<a else "equal"
def matrix():return {a:{b:0 for b in LABELS} for a in LABELS}
def make_bucket(metrics,targets):
    return dict(edge_count=0,survey_transition=matrix(),panel_transition=matrix(),joint_transition=matrix(),
                survey_per_metric=[dict(metric=m["metric"],group_transition=matrix(),
                    constraint_transitions=[matrix() for _ in m["constraints"]],
                    rate_directions={n:{v:0 for v in DIRECTIONS} for n in RATE_ORDER}) for m in metrics],
                panel_target_transitions=[matrix() for _ in targets],
                simultaneous=Counter())
def actual(q):
    common=q["common_request"]
    sq=common["survey_request"];ss=common["survey_stdout_sha256"]
    sr=dict(joint_request=sq,joint_stdout_sha256=ss)
    files=pinned()
    with tempfile.TemporaryDirectory(prefix="l20-e3-") as tmp:
        root=Path(tmp)
        for rel,b in files:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        e=call(root,E2,common,q["common_stdout_sha256"])
        l=call(root,SENS,sr,q["sensitivity_stdout_sha256"])
    need(e["schema"]=="pocket.lattice.l20.survey_panel_common_support.v1" and l["schema"]=="pocket.lattice.l10.one_bit_sensitivity.v1")
    need(e["survey_stdout_sha256"]==l["joint_stdout_sha256"]==ss and e["panel_stdout_sha256"]==common["panel_stdout_sha256"])
    need(e["compatibility_mode"]==MODE and e["actual_eligibility_inferred"] is False and l["actual_eligibility_inferred"] is False)
    return e,l

def subsets(values):
    return [frozenset(c) for n in range(len(values)+1) for c in itertools.combinations(values,n)]

def case(q,on):
    s=q["survey_request"];p=q["panel_request"];waves=s["coupled_request"]["waves"];names=[w["wave_id"] for w in waves]
    # Sets independently constructed from explicit per-wave records; no
    # input record lookup across waves except the validated shared literals.
    es=[];os=[];cs=[];ins=[]
    for j,w in enumerate(waves):
        elig={r["id"] for r in w["records"] if r["eligibility"]=="eligible" or (j,r["id"]) in on}
        invited={r["id"] for r in w["records"] if r["invited"]}
        es.append(elig);ins.append(invited)
        os.append({r["id"] for r in w["records"] if r["response_status"] in ("complete","partial")} & elig & invited)
        cs.append({r["id"] for r in w["records"] if r["response_status"]=="complete"} & elig & invited)
    sc=[];rates=[];sg=[];si=[]
    for m in s["metrics"]:
        n=m["metric"];num=cs if n.endswith("_complete") else os
        den=[a&b for a,b in zip(es,ins)] if n.startswith("invited_") else es
        vals=[v for j in range(2) for v in (len(num[j]),len(den[j]))];sc.append(vals)
        x,y=[Fraction(len(num[j]),len(den[j])) if den[j] else None for j in range(2)]
        d=None if x is None or y is None else y-x;rates.append([x,y,d])
        tests=[None]*len(m["constraints"]) if d is None else [cmp(dict(zip(RATE_ORDER,(x,y,d)))[t["target"]],t["op"],Fraction(t["value"])) for t in m["constraints"]]
        sg.append(conjunction(tests));si.append(tests)
    pc=[];pf=[]
    for t in p["targets"]:
        j=names.index(t["wave"])
        if t["mode"]=="repeat":o,e=os[j],es[j]
        elif t["mode"]=="by_horizon":o,e=set.union(*os[:j+1]),set.union(*es[:j+1])
        else:o,e=set.intersection(*os[:j+1]),set.intersection(*es[:j+1])
        a,b=len(o),len(e);pc.append([a,b])
        v=Fraction(a) if t["measure"]=="observed_count" else Fraction(b) if t["measure"]=="eligible_count" else Fraction(a,b) if b else None
        pf.append(None if v is None else cmp(v,t["op"],Fraction(t["value"])))
    ss=conjunction(sg);ps=conjunction(pf);js=conjunction([ss,ps])
    desc=dict(survey_metric_wave_counts=sc,panel_observed_eligible_pairs=pc,survey_metric_conjunction_satisfied=sg,panel_target_constraint_results=pf,
              survey_conjunction_satisfied=ss,panel_conjunction_satisfied=ps,common_conjunction_satisfied=js)
    return desc,rates,si

def state_space(q,e,l):
    sq=q["survey_request"]["coupled_request"];waves=sq["waves"];shared=set(sq["shared_unknown_ids"])
    unknown=[[(j,r["id"]) for r in w["records"] if r["eligibility"]=="unknown"] for j,w in enumerate(waves)]
    need(len(waves)==2 and sum(map(len,unknown))<=MAX_U and len(sq["roster_ids"])<=MAX_ROSTER)
    need(all((j,i) in unknown[j] for j in range(2) for i in shared))
    # Independent per-wave subset Cartesian product and literal equality
    # filter, not E2's grouped-bit enumeration.
    states={}
    for a,b in itertools.product(subsets(unknown[0]),subsets(unknown[1])):
        if any(((0,i) in a)!=((1,i) in b) for i in shared):continue
        on=a|b;states[on]=case(q,on)
    n=sum(map(len,unknown))-len(shared)
    need(len(states)==1<<n==e["common_assignment_count"]==l["assignment_count"])
    need(n==l["variable_count"] and len(shared)==e["shared_unknown_id_count"]==l["shared_variable_count"] and n-len(shared)==l["occurrence_variable_count"])
    need(sum(map(len,unknown))==e["selected_unknown_cell_count"])
    hist=Counter(canon(v[0]) for v in states.values());expected=[]
    for k,c in hist.items():
        x=json.loads(k);x["assignment_count"]=c;expected.append(x)
    key=lambda x:(x["survey_metric_wave_counts"],x["panel_observed_eligible_pairs"])
    need(sorted(expected,key=key)==e["compatible_joint_vectors"])
    def cnt(k,p):return sum(p(v[0][k]) for v in states.values())
    need(cnt("survey_conjunction_satisfied",lambda x:x is True)==e["survey_satisfying_common_count"]==l["joint_satisfying_assignment_count"])
    need(cnt("survey_conjunction_satisfied",lambda x:x is not None)==e["survey_defined_common_count"]==l["defined_assignment_count"])
    need(cnt("panel_conjunction_satisfied",lambda x:x is True)==e["panel_satisfying_common_count"])
    need(cnt("panel_conjunction_satisfied",lambda x:x is not None)==e["panel_defined_common_count"])
    need(cnt("common_conjunction_satisfied",lambda x:x is True)==e["joint_satisfying_count"])
    need(cnt("common_conjunction_satisfied",lambda x:x is not None)==e["both_defined_count"])
    return states,shared,n

def increment(out,a,b):
    x,ar,ai=a;y,br,bi=b
    out["edge_count"]+=1
    sa,sb=label(x["survey_conjunction_satisfied"]),label(y["survey_conjunction_satisfied"])
    pa,pb=label(x["panel_conjunction_satisfied"]),label(y["panel_conjunction_satisfied"])
    ja,jb=label(x["common_conjunction_satisfied"]),label(y["common_conjunction_satisfied"])
    out["survey_transition"][sa][sb]+=1;out["panel_transition"][pa][pb]+=1;out["joint_transition"][ja][jb]+=1
    out["simultaneous"][sa,sb,pa,pb]+=1
    for j,row in enumerate(out["survey_per_metric"]):
        row["group_transition"][label(x["survey_metric_conjunction_satisfied"][j])][label(y["survey_metric_conjunction_satisfied"][j])]+=1
        for h,m in enumerate(row["constraint_transitions"]):m[label(ai[j][h])][label(bi[j][h])]+=1
        for h,n in enumerate(RATE_ORDER):row["rate_directions"][n][direction(ar[j][h],br[j][h])]+=1
    for j,m in enumerate(out["panel_target_transitions"]):m[label(x["panel_target_constraint_results"][j])][label(y["panel_target_constraint_results"][j])]+=1

def verify_bucket(b,actual):
    n=b["edge_count"]
    need(n==actual["edge_count"] and b["survey_transition"]==actual["joint_transition"] and b["survey_per_metric"]==actual["per_metric"])
    for m in (b["survey_transition"],b["panel_transition"],b["joint_transition"],*b["panel_target_transitions"]):need(sum(y for x in m.values() for y in x.values())==n)
    c=b.pop("simultaneous");need(sum(c.values())==n)
    s=matrix();p=matrix();j=matrix()
    joint=lambda x,y:"undefined" if "undefined" in (x,y) else "pass" if x==y=="pass" else "fail"
    for (a,z,d,w),count in c.items():
        s[a][z]+=count;p[d][w]+=count;j[joint(a,d)][joint(z,w)]+=count
    need(s==b["survey_transition"] and p==b["panel_transition"] and j==b["joint_transition"])
    b["simultaneous_transitions"]=[dict(survey_from=a,survey_to=z,panel_from=d,panel_to=w,edge_count=c[a,z,d,w]) for a,z,d,w in itertools.product(LABELS,repeat=4)]

def verify_sum(a,b,c):
    if type(a) is int:need(a==b+c)
    elif type(a) is dict:
        need(a.keys()==b.keys()==c.keys())
        for k in a:verify_sum(a[k],b[k],c[k])
    elif type(a) is list:
        need(len(a)==len(b)==len(c))
        for x,y,z in zip(a,b,c):verify_sum(x,y,z)
    else:need(a==b==c)

def audit(q):
    need(type(q) is dict and set(q)=={"common_request","common_stdout_sha256","sensitivity_stdout_sha256"} and len(canon(q))<=MAX_INPUT)
    cq=q["common_request"];need(type(cq) is dict and set(cq)=={"survey_request","survey_stdout_sha256","panel_request","panel_stdout_sha256","compatibility"} and len(canon(cq))<=2*1024*1024)
    compat(cq["compatibility"]=={"mode":MODE})
    e,l=actual(q);states,shared,n=state_space(cq,e,l)
    metrics=cq["survey_request"]["metrics"];targets=cq["panel_request"]["targets"]
    out=make_bucket(metrics,targets);by={k:make_bucket(metrics,targets) for k in ("shared","occurrence")}
    # Direct partial-order adjacency of independent wave sets; a shared bit
    # adds exactly two corresponding coordinates, an occurrence adds one.
    for x,a in states.items():
        for y,b in states.items():
            if not x<y:continue
            diff=y-x
            if len(diff)==1 and next(iter(diff))[1] not in shared:kind="occurrence"
            elif len(diff)==2 and len({i for _,i in diff})==1 and next(iter(diff))[1] in shared:kind="shared"
            else:continue
            increment(out,a,b);increment(by[kind],a,b)
    per=(len(states)//2 if n else 0)
    need(out["edge_count"]==n*per<=1024 and by["shared"]["edge_count"]==len(shared)*per and by["occurrence"]["edge_count"]==(n-len(shared))*per)
    verify_bucket(out,l["all_edges"])
    for k,b in by.items():verify_bucket(b,l["by_variable_kind"][k])
    verify_sum(out,by["shared"],by["occurrence"])
    return dict(schema="pocket.lattice.l20.survey_panel_common_sensitivity.v1",request_sha256=sha(canon(q)),
                common_stdout_sha256=q["common_stdout_sha256"],sensitivity_stdout_sha256=q["sensitivity_stdout_sha256"],
                survey_stdout_sha256=e["survey_stdout_sha256"],panel_stdout_sha256=e["panel_stdout_sha256"],compatibility_mode=MODE,
                scope="Exact anonymous hypothetical one-bit edges within the explicit E2 compatible binary survey/panel subset, not the full panel space, actual eligibility/retention, likelihood, population or source truth.",
                common_assignment_count=len(states),panel_standalone_completions_outside_compatible_subset=e["panel_standalone_completions_outside_compatible_subset"],
                joint_satisfying_count=e["joint_satisfying_count"],common_both_defined_count=e["both_defined_count"],
                variable_count=n,shared_variable_count=len(shared),occurrence_variable_count=n-len(shared),all_edges=out,by_variable_kind=by,
                actual_eligibility_inferred=False,assignment_selected=False,source_completeness_verified=False)

def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canon(audit(q))+b"\n";need(len(out)<=MAX_OUTPUT)
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_COMMON_SENSITIVITY"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
