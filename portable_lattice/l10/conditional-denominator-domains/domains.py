"""Exact anonymous denominator domain support over one hypothetical model."""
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
MAX_WIRE=MAX_G+4096
MAX_OUTPUT=1048576
ORDER=("shared","before_occurrence","after_occurrence")
COORDS=("before_rate","after_rate","change")
STATES=("outside","undefined","pass","fail")
OPS={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
METRICS={"eligible_complete":(False,False),"invited_eligible_complete":(True,False),"eligible_nonexcluded_recorded_response":(False,True),"invited_eligible_nonexcluded_recorded_response":(True,True)}
def need(v):
    if not v:raise ValueError("INVALID_DOMAINS")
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
def validate(q):
    exact(q,("request","stdout_sha256","domains"))
    need(type(q["stdout_sha256"]) is str and re.fullmatch("[0-9a-f]{64}",q["stdout_sha256"]) is not None)
    g=q["request"];exact(g,("profile_request","profile_stdout_sha256","eligibility_count_intervals"))
    f=g["profile_request"];exact(f,("joint_request","joint_stdout_sha256"))
    c=f["joint_request"];exact(c,("coupled_request","metrics"))
    m=c["metrics"];need(type(m) is list and len(m)==2)
    for x in m:exact(x,("metric","constraints","receipt_sha256"))
    names=[x["metric"] for x in m];need(len(set(names))==2 and all(x in METRICS for x in names))
    domains=q["domains"];need(type(domains) is list and 1<=len(domains)<=4)
    for group in domains:
        need(type(group) is list and len(group)==4)
        for x in group:
            exact(x,("minimum","maximum"));need(type(x["minimum"]) is int and type(x["maximum"]) is int and 0<=x["minimum"]<=x["maximum"]<=5000)
    return g,names,domains
def fits(values,ranges):return all(t["minimum"]<=n<=t["maximum"] for t,n in zip(ranges,values))
def bucket():return dict(joint=Counter(),denominator=Counter(),signatures={},pairs=set())
def add(b,den,label,pair):
    b["joint"][label]+=1;b["denominator"][tuple(v>0 for v in den)]+=1
    sig=b["signatures"].setdefault(den,dict(n=0,labels=set(),pairs=set()));sig["n"]+=1;sig["labels"].add(label)
    if pair is not None:sig["pairs"].add(pair);b["pairs"].add(pair)
def report(b,mask):
    sig=b["signatures"];j=b["joint"];n=sum(j.values())
    hist=Counter();mass=Counter()
    for x in sig.values():
        k=len(x["pairs"]);hist[k]+=1;mass[k]+=x["n"]
    need(sum(mass.values())==sum(b["denominator"].values())==n)
    return dict(mask=mask,assignment_count=n,joint_counts={k:j[k] for k in ("pass","fail","undefined")},
      distinct_denominator_signatures=len(sig),signatures_with_zero_denominator=sum(0 in d for d in sig),
      mixed_pass_fail_signatures=sum({"pass","fail"}<=x["labels"] for x in sig.values()),
      signature_pair_count_histogram=[dict(distinct_defined_pairs=k,signature_count=v) for k,v in sorted(hist.items())],
      signature_pair_assignment_mass=[dict(distinct_defined_pairs=k,assignment_count=v) for k,v in sorted(mass.items())],
      denominator_positive_patterns=[dict(denominator_positive=list(k),assignment_count=v) for k,v in sorted(b["denominator"].items())],
      distinct_defined_pairs=len(b["pairs"]))
def compute(g,names,domains):
    c=g["profile_request"]["joint_request"];m=c["metrics"];model=c["coupled_request"];shared=set(model["shared_unknown_ids"])
    ksets=[];unknown=[];inv=[];complete=[];recorded=[]
    for wave in model["waves"]:
        rows=wave["records"]
        ksets.append({r["id"] for r in rows if r["eligibility"]=="eligible"})
        unknown.append({r["id"] for r in rows if r["eligibility"]=="unknown"})
        inv.append({r["id"] for r in rows if r["invited"]})
        complete.append({r["id"] for r in rows if r["invited"] and r["response_status"]=="complete"})
        recorded.append({r["id"] for r in rows if r["invited"] and r["response_status"] in ("complete","partial")})
    need(shared<=unknown[0] and shared<=unknown[1]);groups=(shared,unknown[0]-shared,unknown[1]-shared);nvars=sum(map(len,groups));need(nvars<=12)
    full=1<<nvars;glob=acc();allb=bucket();buckets=[bucket() for _ in range(1<<len(domains))]
    for s,a,b in itertools.product(*(subsets(x) for x in groups)):
        k=(len(s),len(a),len(b))
        if not fits(k,g["eligibility_count_intervals"]):continue
        eligible=(ksets[0]|s|a,ksets[1]|s|b);rates=[];den=[];flags=[]
        for name in names:
            invited_only,partial=METRICS[name];num=recorded if partial else complete;r=[]
            for w,e in enumerate(eligible):
                d=e&inv[w] if invited_only else e;den.append(len(d));r.append(Fraction(len(d&num[w]),len(d)) if d else None)
            r.append(r[1]-r[0] if None not in r else None);rates.append(r)
        for metric,r in zip(m,rates):
            if r[2] is None:flags.append(None)
            else:
                vals=dict(zip(COORDS,r));flags.append(all(OPS[t["op"]](vals[t["target"]],Fraction(t["value"])) for t in metric["constraints"]))
        label="undefined" if None in flags else "pass" if all(flags) else "fail"
        glob["joint"][label]+=1;glob["strata"].add(k)
        for j,row in enumerate(rates):
            for l,x in enumerate(row):
                if x is not None:glob["coords"][j][l].append(x)
        pair=None if label=="undefined" else (rates[0][2],rates[1][2])
        if pair is not None:glob["pairs"].add(pair)
        den=tuple(den);mask=sum(1<<i for i,d in enumerate(domains) if fits(den,d))
        add(buckets[mask],den,label,pair);add(allb,den,label,pair)
    summary=summarize(glob,names,full);need(set().union(*(x["pairs"] for x in buckets))==glob["pairs"]==allb["pairs"])
    need(sum(sum(b["joint"].values()) for b in buckets)==summary["conditional_assignment_count"])
    need(all(sum(b["joint"][k] for b in buckets)==v for k,v in summary["conditional_joint_counts"].items()))
    need(sum(len(b["signatures"]) for b in buckets)==len(allb["signatures"]))
    return summary,buckets,allb
def audit(q):
    g,names,domains=validate(q);o=actual([{"request":g,"stdout_sha256":q["stdout_sha256"]}])[0]
    s,buckets,allb=compute(g,names,domains)
    need(o["schema"]=="pocket.lattice.l10.conditional_rate_support.v1" and o["request_sha256"]==sha(canon(g)) and o["profile_stdout_sha256"]==g["profile_stdout_sha256"] and o["eligibility_count_intervals"]==g["eligibility_count_intervals"] and o["eligibility_count_order"]==list(ORDER))
    need(all(o[k] is False for k in ("actual_eligibility_inferred","assignment_selected","probability_estimated","population_inference_verified")))
    need(all(o[k]==v for k,v in s.items()))
    masks=[report(b,i) for i,b in enumerate(buckets)]
    domains_out=[]
    for i in range(len(domains)):
        selected=[b for k,b in enumerate(buckets) if k&(1<<i)]
        counts={k:sum(b["joint"][k] for b in selected) for k in ("pass","fail","undefined")}
        domains_out.append(dict(domain_index=i,assignment_count=sum(counts.values()),joint_counts=counts,distinct_defined_pairs=len(set().union(*(b["pairs"] for b in selected))),distinct_denominator_signatures=sum(len(b["signatures"]) for b in selected)))
    return dict(schema="pocket.lattice.l10.conditional_denominator_domains.v1",input_sha256=sha(canon(q)),g_request_sha256=o["request_sha256"],g_stdout_sha256=q["stdout_sha256"],metric_order=names,
      denominator_order=["metric_1_before","metric_1_after","metric_2_before","metric_2_after"],full_assignment_count=s["full_assignment_count"],conditional_assignment_count=s["conditional_assignment_count"],outside_condition_count=s["full_assignment_count"]-s["conditional_assignment_count"],status=s["status"],joint_counts=s["conditional_joint_counts"],
      distinct_defined_pairs=len(allb["pairs"]),distinct_denominator_signatures=len(allb["signatures"]),uncovered_assignment_count=masks[0]["assignment_count"],masks=masks,domain_projections=domains_out,
      scope="Anonymous finite hypothetical cases under explicit caller reporting domains; overlap is partitioned by membership mask, distinct pair support is nonadditive.",
      actual_eligibility_inferred=False,assignment_selected=False,probability_estimated=False,population_inference_verified=False,rate_values_disclosed=False,signature_values_disclosed=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);need(len(raw)<=MAX_WIRE)
        v=decode(raw);need(len(canon(v))<=MAX_WIRE);out=canon(audit(v))+b"\n";need(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):
        sys.stderr.buffer.write(b'{"error":"INVALID_DENOMINATOR_DOMAINS_OR_PIN"}\n');return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
