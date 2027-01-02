"""Count-only two distinct survey metrics in one explicit coupled assignment space."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=1048576
MAX_OUTPUT=4*1048576
MAX_VARIABLES=12
PINS=(
    ("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
    ("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
    ("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
    ("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
)
ENTRY="portable_lattice/l10/joint-feasibility/joint_feasibility.py"
METRICS={
    "eligible_complete":(False,{"complete"}),
    "invited_eligible_complete":(True,{"complete"}),
    "eligible_nonexcluded_recorded_response":(False,{"complete","partial"}),
    "invited_eligible_nonexcluded_recorded_response":(True,{"complete","partial"}),
}
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_MULTI_METRIC_JOINT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def number(_):raise Refused("INVALID_MULTI_METRIC_JOINT")
def checked():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def receipts(q):
    files=checked();results=[]
    with tempfile.TemporaryDirectory(prefix="l10-multi-metric-") as tmp:
        root=Path(tmp)
        for f,b in files:
            path=root/f;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        for m in q["metrics"]:
            exact=dict(coupled_request=q["coupled_request"],metric=m["metric"],constraints=m["constraints"])
            p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=canon(exact),capture_output=True,
                             cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
            require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_INPUT+1 and sha(p.stdout)==m["receipt_sha256"])
            r=json.loads(p.stdout);require(p.stdout==canon(r)+b"\n");require(r["schema"]=="pocket.lattice.l10.joint_feasibility.v1" and r["metric"]==m["metric"] and r["conditional_on_both_positive_denominators"] is True)
            results.append(r)
    a,b=results
    require(a["coupled_request_sha256"]==b["coupled_request_sha256"] and a["reviewed_a_receipt_sha256"]==b["reviewed_a_receipt_sha256"] and a["assignment_count"]==b["assignment_count"])
    return results
def assignment_vectors(spec,metrics):
    rows=[{r["id"]:r for r in w["records"]} for w in spec["waves"]]
    unknown=[set(x for x,v in w.items() if v["eligibility"]=="unknown") for w in rows]
    shared=set(spec["shared_unknown_ids"])
    # Union explicit shared unknowns into one common variable; otherwise
    # identical ID strings across waves stay separate unknown occurrences.
    variables=[((0,x),(1,x)) for x in sorted(shared)]
    variables.extend(((i,x),) for i in range(2) for x in sorted(unknown[i]-shared))
    require(len(variables)<=MAX_VARIABLES)
    def effect(row,metric):
        invited_only,statuses=METRICS[metric]
        return int(row["invited"] and row["response_status"] in statuses),int(not invited_only or row["invited"])
    base=[0]*8;effects=[]
    for j,m in enumerate(metrics):
        for i,w in enumerate(rows):
            for r in w.values():
                if r["eligibility"]=="eligible":
                    n,d=effect(r,m);pos=4*j+2*i;base[pos]+=n;base[pos+1]+=d
    for var in variables:
        delta=[0]*8
        for i,x in var:
            require(x in unknown[i])
            for j,m in enumerate(metrics):
                n,d=effect(rows[i][x],m);pos=4*j+2*i;delta[pos]=n;delta[pos+1]=d
        effects.append(delta)
    vectors=Counter()
    for bits in itertools.product((False,True),repeat=len(variables)):
        v=base[:]
        for bit,e in zip(bits,effects):
            if bit:v=[a+b for a,b in zip(v,e)]
        require(all(0<=v[i]<=v[i+1] for i in (0,2,4,6)))
        vectors[tuple(v)]+=1
    require(sum(vectors.values())==2**len(variables))
    return vectors
def compare(a,op,b):return {"<":a<b,"<=":a<=b,"==":a==b,">=":a>=b,">":a>b}[op]
def audit(q):
    require(type(q) is dict and set(q)=={"coupled_request","metrics"} and len(canon(q))<=MAX_INPUT)
    m=q["metrics"];require(type(m) is list and len(m)==2)
    for g in m:
        require(type(g) is dict and set(g)=={"metric","constraints","receipt_sha256"} and type(g["metric"]) is str and g["metric"] in METRICS
                and type(g["constraints"]) is list and 1<=len(g["constraints"])<=8 and type(g["receipt_sha256"]) is str
                and re.fullmatch("[0-9a-f]{64}",g["receipt_sha256"]) is not None)
    require(m[0]["metric"]!=m[1]["metric"])
    bs=receipts(q)
    vectors=assignment_vectors(q["coupled_request"],[g["metric"] for g in m])
    total=sum(vectors.values());require(total==bs[0]["assignment_count"])
    group=[dict(defined=0,undefined_before=0,undefined_after=0,undefined_both=0,satisfying=0,common_satisfying=0,individual=[0]*len(b["constraint_results"])) for b in bs]
    joint=defined=0;patterns=Counter();out=[]
    for v,count in sorted(vectors.items()):
        pattern=tuple(v[i]>0 for i in (1,3,5,7));patterns[pattern]+=count
        pairs=[list(v[4*i:4*i+4]) for i in range(2)]
        values=[];group_defined=[];sat=[];each=[]
        for i,(n,d,nn,dd) in enumerate(pairs):
            before=Fraction(n,d) if d else None;after=Fraction(nn,dd) if dd else None
            diff=after-before if before is not None and after is not None else None
            values.append([None if x is None else str(x) for x in (before,after,diff)])
            p=group[i];own=d>0 and dd>0;group_defined.append(own)
            p["defined"]+=count if own else 0
            p["undefined_before"]+=count if not d else 0
            p["undefined_after"]+=count if not dd else 0
            p["undefined_both"]+=count if not d and not dd else 0
            if not own:
                each.append([None]*len(bs[i]["constraint_results"]));sat.append(None);continue
            vals={"before_rate":before,"after_rate":after,"change":diff}
            tests=[]
            for j,c in enumerate(bs[i]["constraint_results"]):
                t=Fraction(c["value"]["numerator"],c["value"]["denominator"])
                yes=compare(vals[c["target"]],c["op"],t)
                p["individual"][j]+=count if yes else 0;tests.append(yes)
            each.append(tests);hit=all(tests);sat.append(hit);p["satisfying"]+=count if hit else 0
        all_defined=all(group_defined);conjunction=all(sat) if all_defined else None
        defined+=count if all_defined else 0;joint+=count if conjunction else 0
        for i,p in enumerate(group):p["common_satisfying"]+=count if all_defined and sat[i] else 0
        out.append(dict(metric_wave_counts=pairs,metric_rates=values,assignment_count=count,
                        metric_constraint_results=each,metric_conjunction_satisfied=sat,conjunction_satisfied=conjunction))
    summaries=[]
    for i,(p,b) in enumerate(zip(group,bs)):
        d=p["defined"];found=p["satisfying"];ownclass="feasible" if found else "infeasible" if d else "undefined_only"
        require(d==b["both_defined_assignment_count"] and total-d==b["undefined_assignment_count"]
                and p["undefined_before"]==b["before_undefined_assignment_count"]
                and p["undefined_after"]==b["after_undefined_assignment_count"] and p["undefined_both"]==b["both_undefined_assignment_count"]
                and found==b["satisfying_assignment_count"] and d-found==b["defined_nonsatisfying_assignment_count"]
                and p["individual"]==[c["satisfying_assignment_count"] for c in b["constraint_results"]]
                and ownclass==b["classification"])
        require(joint<=p["common_satisfying"]<=found<=d<=total)
        summaries.append(dict(metric=b["metric"],b_stdout_sha256=m[i]["receipt_sha256"],classification=ownclass,
            both_defined_assignment_count=d,undefined_assignment_count=total-d,before_undefined_assignment_count=p["undefined_before"],
            after_undefined_assignment_count=p["undefined_after"],both_undefined_assignment_count=p["undefined_both"],
            satisfying_assignment_count=found,defined_nonsatisfying_assignment_count=d-found,
            satisfying_all_metrics_defined_assignment_count=p["common_satisfying"],
            constraint_results=[{k:x[k] for k in ("target","op","value","satisfying_assignment_count")} for x in b["constraint_results"]],
            each_constraint_individually_attainable_jointly_impossible=b["each_constraint_individually_attainable_jointly_impossible"]))
    require(sum(patterns.values())==total and 0<=joint<=defined<=total)
    report=dict(schema="pocket.lattice.l10.multi_metric_joint.v1",
        scope="Two distinct supplied-input survey metric constraints in the same explicit coupled hypothetical eligibility assignment space, not actual eligibility, population rates, representativeness, probability or source completeness.",
        request_sha256=sha(canon(q)),coupled_request_sha256=bs[0]["coupled_request_sha256"],reviewed_a_receipt_sha256=bs[0]["reviewed_a_receipt_sha256"],
        assignment_count=total,all_metrics_defined_assignment_count=defined,undefined_assignment_count=total-defined,
        joint_satisfying_assignment_count=joint,all_metrics_defined_nonsatisfying_assignment_count=defined-joint,
        classification="feasible" if joint else "infeasible" if defined else "undefined_only",
        each_metric_group_individually_attainable_among_all_defined_but_jointly_impossible=bool(defined and not joint and all(p["common_satisfying"] for p in group)),
        each_metric_group_individually_attainable_in_own_defined_scope=all(p["satisfying"]>0 for p in group),
        metric_results=summaries,undefined_pattern_order=["metric_1_before","metric_1_after","metric_2_before","metric_2_after"],
        undefined_patterns=[dict(denominator_positive=list(k),assignment_count=v) for k,v in sorted(patterns.items())],
        joint_vectors=out,actual_eligibility_inferred=False,source_completeness_verified=False)
    require(len(canon(report))+1<=MAX_OUTPUT)
    return report
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_MULTI_METRIC_JOINT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
