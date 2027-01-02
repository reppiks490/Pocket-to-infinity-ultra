"""Exact caller three-wave support conjunction over actual anonymous J profiles."""
import hashlib,json,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l12/three-wave-common-support/three_common.py",9652,"f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361"),
("portable_lattice/l12/common-eligible-denominators/common_eligible.py",9917,"3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2"),
("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"))
MAX_INPUT=524288+4096
MAX_J=524288+1024
MAX_OUTPUT=16384
ORDER=("min_common_denominator","adjacent_difference_0_1","adjacent_difference_1_2","min_all_three_observed_rate")
def need(v):
    if not v:raise ValueError("INVALID_TRIPLE_GATE")
def exact(x,ks):need(type(x) is dict and set(x)==set(ks))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(pairs):
    d={}
    for k,v in pairs:need(k not in d);d[k]=v
    return d
def integer(s):
    need(s!="-0" and len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def bad(_):raise ValueError("INVALID_NUMBER")
def decode(raw):return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def count(x,hi=6561):need(type(x) is int and 0<=x<=hi);return x
def rational(s,lo,hi):
    need(type(s) is str and re.fullmatch(r"(?:0|-?[1-9][0-9]{0,9})(?:/[1-9][0-9]{0,9})?",s) is not None)
    v=Fraction(s);need(abs(v.numerator)<=10**9 and v.denominator<=10**9 and lo<=v<=hi);return v
def request_shape(q):
    exact(q,("three_wave_request","three_wave_stdout_sha256","min_common_denominator","adjacent_difference_ranges","min_all_three_observed_rate"))
    need(type(q["three_wave_stdout_sha256"]) is str and re.fullmatch("[0-9a-f]{64}",q["three_wave_stdout_sha256"]) is not None)
    floor=count(q["min_common_denominator"],64);need(floor>=1)
    rr=q["adjacent_difference_ranges"];need(type(rr) is list and len(rr)==2);ranges=[]
    for r in rr:
        exact(r,("minimum","maximum"));a,b=rational(r["minimum"],-1,1),rational(r["maximum"],-1,1);need(a<=b);ranges.append((a,b))
    return floor,ranges,rational(q["min_all_three_observed_rate"],0,1)
def actual(req,pin):
    raw=canon(req);need(len(raw)<=MAX_J)
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;need(not p.is_symlink() and not p.parent.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        need(len(b)==n and sha(b)==h);held.append((rel,b))
    with tempfile.TemporaryDirectory(prefix="l12-triple-reviewed-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        r=subprocess.run([sys.executable,"-I","-B",str(root/PINS[0][0])],input=raw,capture_output=True,cwd=td,timeout=120,env={"PATH":"/usr/bin:/bin","LC_ALL":"C","TZ":"UTC"})
    need(r.returncode==0 and not r.stderr and len(r.stdout)<=4*1024*1024 and sha(r.stdout)==pin)
    out=decode(r.stdout);need(canon(out)+b"\n"==r.stdout and out["schema"]=="pocket.lattice.l12.three_wave_common_support.v1" and out["request_sha256"]==sha(raw))
    need(out["joint_stdout_sha256"]==req["joint_stdout_sha256"] and out["nominated_target_indices"]==req["target_indices"])
    need(all(out[k] is False for k in ("actual_eligibility_inferred","assignment_selected","population_inference_verified","source_completeness_verified")))
    return out
def support(values):
    return dict(distinct_defined_values=len(values),minimum=str(min(values)) if values else None,maximum=str(max(values)) if values else None)
def profile_domain(domain,roster,policy):
    exact(domain,("completion_count","common_defined_completion_count","common_undefined_completion_count","common_denominator_counts","common_rate_support","adjacent_common_rate_difference_support","all_three_common_observed_rate_support","profiles"))
    floor,thresholds,minrate=policy
    total=count(domain["completion_count"]);profiles=domain["profiles"];need(type(profiles) is list and len(profiles)<=total)
    seen={};denhist=Counter();cond=Counter();zero=0;rates=[set() for _ in range(3)];diffs=[set(),set()];joint_rates=set()
    for p in profiles:
        exact(p,("eligible_mask_counts","own_eligible_counts","pairwise_eligible_counts","common_eligible_count","common_observed_counts","all_three_observed_count","completion_count"))
        mask=p["eligible_mask_counts"];need(type(mask) is list and len(mask)==8);mask=tuple(count(v,roster) for v in mask);need(sum(mask)==roster)
        den=count(p["common_eligible_count"],roster);need(den==mask[7])
        own=[sum(mask[m] for m in range(8) if m&(1<<i)) for i in range(3)]
        pairs=[sum(mask[m] for m in range(8) if m&(1<<i) and m&(1<<j)) for i,j in ((0,1),(0,2),(1,2))]
        need(p["own_eligible_counts"]==own and p["pairwise_eligible_counts"]==pairs)
        obs=p["common_observed_counts"];need(type(obs) is list and len(obs)==3);obs=tuple(count(v,den) for v in obs)
        both=count(p["all_three_observed_count"],den);need(max(0,sum(obs)-2*den)<=both<=min(obs))
        n=count(p["completion_count"]);need(n>0);key=(mask,obs,both);need(key not in seen);seen[key]=n
        denhist[den]+=n
        if not den:zero+=n;continue
        rr=[Fraction(v,den) for v in obs];dd=(rr[1]-rr[0],rr[2]-rr[1]);all3=Fraction(both,den)
        for i,v in enumerate(rr):rates[i].add(v)
        for i,v in enumerate(dd):diffs[i].add(v)
        joint_rates.add(all3)
        flags=(den>=floor,thresholds[0][0]<=dd[0]<=thresholds[0][1],thresholds[1][0]<=dd[1]<=thresholds[1][1],all3>=minrate)
        cond[sum(1<<i for i,v in enumerate(flags) if v)]+=n
    positive=sum(cond.values())
    need(sum(seen.values())==total==zero+positive==sum(denhist.values()))
    need(domain["common_defined_completion_count"]==positive and domain["common_undefined_completion_count"]==zero)
    need(domain["common_denominator_counts"]==[dict(denominator=d,completion_count=v) for d,v in sorted(denhist.items())])
    need(domain["common_rate_support"]==[support(v) for v in rates] and domain["adjacent_common_rate_difference_support"]==[support(v) for v in diffs] and domain["all_three_common_observed_rate_support"]==support(joint_rates))
    marg=[sum(n for m,n in cond.items() if m&(1<<i)) for i in range(4)];joint=cond[15]
    below=positive-marg[0];need(joint<=min(marg) and below>=0)
    label="empty_domain" if not total else "no_defined_common" if not positive else "joint_supported" if joint else "joint_unsupported"
    return seen,dict(completion_count=total,defined_common=positive,undefined_common=zero,below_minimum_common=below,marginal_passing=marg,joint_passing=joint,joint_nonsatisfying=positive-joint,condition_mask_counts=[dict(mask=m,completion_count=n) for m,n in sorted(cond.items()) if n],classification=label,individually_attainable_joint_impossible=bool(positive and not joint and all(marg)))
def audit(q):
    policy=request_shape(q);h=actual(q["three_wave_request"],q["three_wave_stdout_sha256"])
    roster=count(h["baseline_roster_count"],64);unknown=count(h["unknown_cell_count"],8);need(h["independent_completion_count"]==3**unknown)
    total=count(h["coupled_completion_count"]);need(0<total<=3**unknown)
    classes=h["original_conjunction_counts"];exact(classes,("true","false","undefined"));need(sum(count(v) for v in classes.values())==total)
    need(h["eligible_mask_order"]==list(range(8)) and h["pairwise_index_order"]==[[0,1],[0,2],[1,2]])
    a,ad=profile_domain(h["all_admissible"],roster,policy);t,td=profile_domain(h["original_conjunction_true"],roster,policy)
    need(ad["completion_count"]==total and td["completion_count"]==classes["true"])
    need(all(k in a and n<=a[k] for k,n in t.items()))
    need(td["joint_passing"]<=ad["joint_passing"] and all(x<=y for x,y in zip(td["marginal_passing"],ad["marginal_passing"])))
    return dict(schema="pocket.lattice.l12.triple_common_support_gate.v1",request_sha256=sha(canon(q)),three_wave_stdout_sha256=q["three_wave_stdout_sha256"],original_conjunction_counts=classes,condition_order=list(ORDER),
         domains=dict(all_admissible=ad,original_conjunction_true=td),scope="Exact hypothetical triple-common condition support and original TRUE subset; no actual eligibility, likelihood, population or recommendation.",actual_eligibility_inferred=False,assignment_selected=False,rate_values_disclosed=False,population_inference_verified=False)
def main():
    try:
        need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=decode(raw);need(len(canon(q))<=MAX_INPUT);b=canon(audit(q))+b"\n";need(len(b)<=MAX_OUTPUT)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):
        print('{"error":"INVALID_TRIPLE_GATE_OR_PIN"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(b);return 0
if __name__=="__main__":raise SystemExit(main())
