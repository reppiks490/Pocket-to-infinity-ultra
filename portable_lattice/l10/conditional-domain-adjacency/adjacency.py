"""Exact anonymous directed conditional domain adjacency."""
import hashlib,itertools,json,operator,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l10/conditional-denominator-domains/domains.py",12937,"3453281b1a55565b8d0155ca64d42cd80dbe04b8d14da09eb0baeef60c0c900f"),
("portable_lattice/l10/conditional-rate-support/conditional_support.py",9588,"cce72e6feb7c4c9ca2db5a466c5ca50d4fbb6c350e2a2c6f73915d0c1844a09f"),
("portable_lattice/l10/eligibility-count-profile/profile.py",9012,"b5dd6addefe0d419b379c92e7f0bea6ebf10ab367919ad627e1188143f6e0783"),
("portable_lattice/l10/one-bit-sensitivity/sensitivity.py",12398,"ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c"),
("portable_lattice/l10/bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
("portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
("portable_lattice/l10/joint-feasibility/joint_feasibility.py",10217,"e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05"),
("portable_lattice/l10/multi-metric-joint/multi_metric.py",11602,"4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b"),
("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"))
MAX_G=1048576+2048
MAX_WIRE=MAX_G+8192
MAX_OUTPUT=1048576
ORDER=("shared","before_occurrence","after_occurrence")
COORDS=("before_rate","after_rate","change")
STATES=("outside","undefined","pass","fail")
OPS={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
METRICS={"eligible_complete":(False,False),"invited_eligible_complete":(True,False),"eligible_nonexcluded_recorded_response":(False,True),"invited_eligible_nonexcluded_recorded_response":(True,True)}
def need(v):
    if not v:raise ValueError("INVALID_ADJACENCY")
def exact(v,ks):need(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(pairs):
    out={}
    for k,v in pairs:need(k not in out);out[k]=v
    return out
def integer(token):need(re.fullmatch(r"0|[1-9][0-9]{0,3}",token) is not None);v=int(token);need(v<=5000);return v
def bad(_):raise ValueError("INVALID_NUMBER")
def decode(raw):return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
KINDS=("shared","before_occurrence","after_occurrence")
LABELS=("pass","fail","undefined")
def validate(q):
    exact(q,("k_request","k_stdout_sha256","e_stdout_sha256"))
    for key in ("k_stdout_sha256","e_stdout_sha256"):need(type(q[key]) is str and re.fullmatch("[0-9a-f]{64}",q[key]) is not None)
    k=q["k_request"];exact(k,("request","stdout_sha256","domains"))
    f=k["request"]["profile_request"];e=dict(joint_request=f["joint_request"],joint_stdout_sha256=f["joint_stdout_sha256"])
    return k,e
def actual(q,k,e):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;need(not p.is_symlink() and not p.parent.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        need(len(b)==n and sha(b)==h);held.append((rel,b))
    out=[]
    with tempfile.TemporaryDirectory(prefix="l10-reviewed-edge-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        for rel,req,pin in ((PINS[0][0],k,q["k_stdout_sha256"]),(PINS[3][0],e,q["e_stdout_sha256"])):
            raw=canon(req);need(len(raw)<=MAX_WIRE)
            r=subprocess.run([sys.executable,"-I","-B",str(root/rel)],input=raw,capture_output=True,cwd=td,timeout=120,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"})
            need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin)
            a=json.loads(r.stdout);need(canon(a)+b"\n"==r.stdout);out.append(a)
    return out
def fits(values,ranges):return all(t["minimum"]<=n<=t["maximum"] for t,n in zip(ranges,values))
def construct(k,e):
    c=e["joint_request"];m=c["metrics"];names=[x["metric"] for x in m];model=c["coupled_request"];shared=set(model["shared_unknown_ids"])
    fixed=[];unknown=[];inv=[];complete=[];recorded=[]
    for wave in model["waves"]:
        rows=wave["records"]
        fixed.append({r["id"] for r in rows if r["eligibility"]=="eligible"})
        unknown.append({r["id"] for r in rows if r["eligibility"]=="unknown"})
        inv.append({r["id"] for r in rows if r["invited"]})
        complete.append({r["id"] for r in rows if r["invited"] and r["response_status"]=="complete"})
        recorded.append({r["id"] for r in rows if r["invited"] and r["response_status"] in ("complete","partial")})
    need(shared<=unknown[0] and shared<=unknown[1])
    groups=(shared,unknown[0]-shared,unknown[1]-shared)
    variables=[(j,r) for j,g in enumerate(groups) for r in sorted(g)]
    n=len(variables);need(n<=12);full=1<<n
    vcounts={kind:len(g) for kind,g in zip(KINDS,groups)}
    states=[];labels=[];nodes=Counter();outside=Counter()
    denom_groups=[0]*len(KINDS)
    for i,(j,_) in enumerate(variables):denom_groups[j]|=1<<i
    for mask in range(full):
        sets=[set() for _ in KINDS]
        for i,(j,r) in enumerate(variables):
            if mask&(1<<i):sets[j].add(r)
        card=tuple(map(len,sets));eligible=(fixed[0]|sets[0]|sets[1],fixed[1]|sets[0]|sets[2])
        den=[];flags=[]
        for metric in m:
            invited_only,partial=METRICS[metric["metric"]];num=recorded if partial else complete;rates=[]
            for w,s in enumerate(eligible):
                d=s&inv[w] if invited_only else s;den.append(len(d));rates.append(Fraction(len(d&num[w]),len(d)) if d else None)
            if None in rates:flags.append(None)
            else:
                vals=dict(before_rate=rates[0],after_rate=rates[1],change=rates[1]-rates[0])
                flags.append(all(OPS[t["op"]](vals[t["target"]],Fraction(t["value"])) for t in metric["constraints"]))
        label="undefined" if None in flags else "pass" if all(flags) else "fail";labels.append(label)
        if not fits(card,k["request"]["eligibility_count_intervals"]):
            state=(-1,"outside");outside[label]+=1
        else:
            membership=sum(1<<i for i,d in enumerate(k["domains"]) if fits(den,d));state=(membership,label)
        nodes[state]+=1;states.append(state)
    edges=Counter();raw=[Counter() for _ in KINDS]
    expected_out=Counter();expected_in=Counter()
    for i,state in enumerate(states):
        for j,kind in enumerate(KINDS):
            on=(i&denom_groups[j]).bit_count();expected_in[(kind,state)]+=on;expected_out[(kind,state)]+=vcounts[kind]-on
    for i,(j,_) in enumerate(variables):
        bit=1<<i
        for a in range(full):
            if a&bit:continue
            b=a|bit;edges[(KINDS[j],states[a],states[b])]+=1;raw[j][(labels[a],labels[b])]+=1
    observed_out=Counter();observed_in=Counter()
    for (kind,a,b),count in edges.items():
        observed_out[(kind,a)]+=count;observed_in[(kind,b)]+=count
    need(observed_out==expected_out and observed_in==expected_in)
    for j,kind in enumerate(KINDS):
        total=vcounts[kind]*(full//2 if n else 0);need(sum(raw[j].values())==total==sum(v for (k,_,_),v in edges.items() if k==kind))
        for state,count in nodes.items():need(observed_out[(kind,state)]+observed_in[(kind,state)]==count*vcounts[kind])
    edge_count=sum(edges.values());need(edge_count==n*(full//2 if n else 0)<=24576)
    return dict(names=names,vcounts=vcounts,nodes=nodes,outside=outside,edges=edges,raw=raw,labels=Counter(labels),full=full,n=n,edge_count=edge_count)
def matrix(c):return {a:{b:c[(a,b)] for b in LABELS} for a in LABELS}
def compare(q,k,e,kr,er,a):
    need(kr["schema"]=="pocket.lattice.l10.conditional_denominator_domains.v1" and kr["input_sha256"]==sha(canon(k)) and kr["g_stdout_sha256"]==k["stdout_sha256"] and kr["g_request_sha256"]==sha(canon(k["request"])))
    need(er["schema"]=="pocket.lattice.l10.one_bit_sensitivity.v1" and er["request_sha256"]==sha(canon(e)) and er["joint_stdout_sha256"]==e["joint_stdout_sha256"] and re.fullmatch("[0-9a-f]{64}",er["coupled_request_sha256"]) is not None)
    need(kr["metric_order"]==er["metric_order"]==a["names"])
    need(all(kr[x] is False for x in ("actual_eligibility_inferred","assignment_selected","probability_estimated","population_inference_verified","rate_values_disclosed","signature_values_disclosed")))
    need(all(er[x] is False for x in ("actual_eligibility_inferred","assignment_selected","source_completeness_verified")))
    nodes=a["nodes"];full=a["full"];outside=nodes[(-1,"outside")]
    need(kr["full_assignment_count"]==er["assignment_count"]==full and kr["outside_condition_count"]==outside and kr["conditional_assignment_count"]==full-outside)
    need(len(kr["masks"])==1<<len(k["domains"]))
    for mask,x in enumerate(kr["masks"]):
        counts={label:nodes[(mask,label)] for label in LABELS};need(x["mask"]==mask and x["joint_counts"]==counts and x["assignment_count"]==sum(counts.values()))
    need(kr["uncovered_assignment_count"]==sum(nodes[(0,label)] for label in LABELS))
    need(kr["joint_counts"]=={label:sum(n for (m,l),n in nodes.items() if m>=0 and l==label) for label in LABELS})
    need(er["variable_count"]==a["n"] and er["shared_variable_count"]==a["vcounts"]["shared"] and er["occurrence_variable_count"]==a["vcounts"]["before_occurrence"]+a["vcounts"]["after_occurrence"])
    need(er["defined_assignment_count"]==full-a["labels"]["undefined"] and er["joint_satisfying_assignment_count"]==a["labels"]["pass"])
    raw=a["raw"];allraw=sum(raw,Counter());occ=raw[1]+raw[2]
    for expected,actual in ((allraw,er["all_edges"]),(raw[0],er["by_variable_kind"]["shared"]),(occ,er["by_variable_kind"]["occurrence"])):
        need(actual["joint_transition"]==matrix(expected) and actual["edge_count"]==sum(expected.values()))
    need(sum(allraw.values())==a["edge_count"])
    return matrix(allraw)
def audit(q):
    k,e=validate(q);kr,er=actual(q,k,e);a=construct(k,e);em=compare(q,k,e,kr,er,a)
    nodes=[dict(state=list(s),node_count=n) for s,n in sorted(a["nodes"].items()) if n]
    edges=[{"variable_kind":kind,"from":list(s),"to":list(t),"edge_count":v} for (kind,s,t),v in sorted(a["edges"].items())]
    return dict(schema="pocket.lattice.l10.conditional_domain_adjacency.v1",input_sha256=sha(canon(q)),k_request_sha256=sha(canon(k)),k_stdout_sha256=q["k_stdout_sha256"],e_request_sha256=sha(canon(e)),e_stdout_sha256=q["e_stdout_sha256"],metric_order=a["names"],domain_count=len(k["domains"]),node_count=a["full"],edge_count=a["edge_count"],variable_counts=a["vcounts"],nodes=nodes,edges=edges,e_unconditional_joint_transition=em,conditional_assignment_count=kr["conditional_assignment_count"],outside_condition_count=kr["outside_condition_count"],scope="Anonymous exact directed hypothetical 0 to 1 changes; mask -1 outside, mask 0 inside no reporting domain. Sparse positive counts only; absent cells zero. Not actual eligibility, likelihood, selection or recommendation.",actual_eligibility_inferred=False,assignment_selected=False,probability_estimated=False,population_inference_verified=False,rate_values_disclosed=False,signature_values_disclosed=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);need(len(raw)<=MAX_WIRE)
        v=decode(raw);need(len(canon(v))<=MAX_WIRE);out=canon(audit(v))+b"\n";need(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        sys.stderr.buffer.write(b'{"error":"INVALID_DOMAIN_ADJACENCY_OR_PIN"}\n');return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
