"""Explicit hypothetical conditional pair membership; no tuple/identity disclosure."""
import hashlib,itertools,json,operator,re,subprocess,sys
from fractions import Fraction
from collections import Counter
from pathlib import Path
from types import ModuleType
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
MAX_INPUT=1048576+4096
MAX_OUTPUT=1048576
COORDS=("before_rate","after_rate","change")
OPS={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
METRICS={"eligible_complete":(False,False),"invited_eligible_complete":(True,False),
    "eligible_nonexcluded_recorded_response":(False,True),"invited_eligible_nonexcluded_recorded_response":(True,True)}
class PinError(ValueError):pass
def require(x):
    if not x:raise ValueError("INVALID_CONDITIONAL_PAIR_MEMBERSHIP")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(s):return type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
        try:
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or sha(b)!=h:raise PinError("DEPENDENCY_MISMATCH")
        out.append((p,b))
    return out
def load_g():
    p,b=pins()[0];g=ModuleType("_l10_exact_G");g.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),g.__dict__)
    return g
def rational(s):
    require(type(s) is str and re.fullmatch(r"-?(0|[1-9][0-9]{0,8})(/[1-9][0-9]{0,8})?",s) is not None)
    q=Fraction(s);require(str(q)==s and -1<=q<=1);return q
def subsets(group):
    # Each independent shared/before/after bit represented once; <=4096
    # assignments after validation, not Cartesian expansion of both shared copies.
    v=sorted(group)
    for n in range(len(v)+1):
        for s in itertools.combinations(v,n):yield frozenset(s)
def model(q,limits):
    spec=q["coupled_request"];metrics=q["metrics"];shared=set(spec["shared_unknown_ids"]);unknown=[];known=[];invited=[];respond=[]
    for w in spec["waves"]:
        records=w["records"]
        unknown.append({x["id"] for x in records if x["eligibility"]=="unknown"})
        known.append({x["id"] for x in records if x["eligibility"]=="eligible"})
        invited.append({x["id"] for x in records if x["invited"]})
        respond.append(({x["id"] for x in records if x["invited"] and x["response_status"]=="complete"},
                        {x["id"] for x in records if x["invited"] and x["response_status"] in ("complete","partial")}))
    require(shared<=unknown[0] and shared<=unknown[1])
    groups=(shared,unknown[0]-shared,unknown[1]-shared)
    require(sum(map(len,groups))<=12)
    full=1<<sum(map(len,groups));cond_strata=set();pairs=Counter();coords=[[[] for _ in COORDS] for _ in range(2)];joint=Counter()
    cond=0
    for a,b,c in itertools.product(*(subsets(x) for x in groups)):
        k=(len(a),len(b),len(c))
        if not all(x["minimum"]<=n<=x["maximum"] for x,n in zip(limits,k)):continue
        cond+=1;cond_strata.add(k);eligible=(known[0]|a|b,known[1]|a|c)
        changes=[];flags=[]
        for j,m in enumerate(metrics):
            inv,part=METRICS[m["metric"]];rs=[]
            for w,e in enumerate(eligible):
                d=e&invited[w] if inv else e
                rs.append(Fraction(len(d&respond[w][part]),len(d)) if d else None)
            delta=rs[1]-rs[0] if None not in rs else None;rs.append(delta);changes.append(delta)
            for i,x in enumerate(rs):
                if x is not None:coords[j][i].append(x)
            if delta is None:flags.append(None)
            else:
                values=dict(zip(COORDS,rs))
                flags.append(all(OPS[t["op"]](values[t["target"]],Fraction(t["value"])) for t in m["constraints"]))
        label="undefined" if None in flags else "pass" if all(flags) else "fail";joint[label]+=1
        if None not in changes:pairs[tuple(changes)]+=1
    metric_support=[]
    for j,m in enumerate(metrics):
        metric_support.append(dict(metric=m["metric"],coordinates={k:dict(defined_assignment_count=len(v),undefined_assignment_count=cond-len(v),distinct_defined_values=len(set(v)),minimum=str(min(v)) if v else None,maximum=str(max(v)) if v else None) for k,v in zip(COORDS,coords[j])}))
    support=[len({t[j] for t in pairs}) for j in range(2)]
    summary=dict(distinct_joint_tuples=len(pairs),joint_defined_marginal_support_counts=support,marginal_cartesian_tuple_count=support[0]*support[1],unattainable_cartesian_tuple_count=support[0]*support[1]-len(pairs))
    jd=sum(pairs.values());require(jd==joint["pass"]+joint["fail"] and cond==jd+joint["undefined"])
    status="empty_condition" if cond==0 else "joint_undefined_only" if jd==0 else "partial_joint_defined" if joint["undefined"] else "joint_defined"
    return pairs,dict(full_assignment_count=full,conditional_assignment_count=cond,conditional_stratum_count=len(cond_strata),conditional_joint_counts={k:joint[k] for k in ("pass","fail","undefined")},
        joint_defined_assignment_count=jd,joint_undefined_assignment_count=joint["undefined"],status=status,metric_support=metric_support,joint_change_support=summary)
def _audit(req,G):
    pins();exact(req,("conditional_request","conditional_stdout_sha256","target_pairs"));require(len(canon(req))<=MAX_INPUT)
    q=req["conditional_request"];pin=req["conditional_stdout_sha256"];targets=req["target_pairs"]
    require(type(q) is dict and len(canon(q))<=1048576+2048 and digest(pin) and type(targets) is list and 1<=len(targets)<=8)
    parsed=[]
    for pair in targets:
        require(type(pair) is list and len(pair)==2)
        t=tuple(rational(s) for s in pair);require(t not in parsed);parsed.append(t)
    g=G.audit(q);require(sha(canon(g)+b"\n")==pin and g["schema"]=="pocket.lattice.l10.conditional_rate_support.v1" and g["request_sha256"]==sha(canon(q)))
    require(all(g[k] is False for k in ("actual_eligibility_inferred","assignment_selected","probability_estimated","population_inference_verified")))
    pairs,summary=model(q["profile_request"]["joint_request"],q["eligibility_count_intervals"])
    require(all(g[k]==v for k,v in summary.items()))
    jd=summary["joint_defined_assignment_count"];ju=summary["joint_undefined_assignment_count"]
    rows=[]
    for i,(a,b) in enumerate(parsed,1):
        both=pairs[a,b];first=sum(n for (x,y),n in pairs.items() if x==a)-both;second=sum(n for (x,y),n in pairs.items() if y==b)-both
        neither=jd-both-first-second;require(min(both,first,second,neither)>=0)
        require(both+first+second+neither+ju==summary["conditional_assignment_count"])
        label="empty_condition" if not jd and not ju else "joint_undefined_only" if not jd else "joint_member" if both else "marginally_supported_joint_absent" if first and second else "not_joint_member"
        rows.append(dict(query_ordinal=i,target_pair_sha256=sha(canon(targets[i-1])),both_match=both,first_only=first,second_only=second,neither=neither,joint_undefined=ju,
            first_marginal_matches=both+first,second_marginal_matches=both+second,membership_status=label))
    out=dict(schema="pocket.lattice.l10.conditional_pair_membership.v1",scope="Explicit target pair membership among supplied conditional hypothetical cases, joint-defined subset only; no actual rate, selected eligibility or population inference.",
        request_sha256=sha(canon(req)),conditional_stdout_sha256=pin,full_assignment_count=summary["full_assignment_count"],
        conditional_assignment_count=summary["conditional_assignment_count"],joint_defined_assignment_count=jd,joint_undefined_assignment_count=ju,status=summary["status"],
        conditional_stratum_count=summary["conditional_stratum_count"],joint_change_support=summary["joint_change_support"],query_count=len(rows),queries=rows,
        actual_eligibility_inferred=False,assignment_selected=False,probability_estimated=False,population_inference_verified=False,rate_values_disclosed=False)
    require(len(canon(out))+1<=MAX_OUTPUT);return out
def audit(req):return _audit(req,load_g())
def main():
    try:
        require(not sys.argv[1:]);G=load_g();raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=G.F.E.unique,parse_int=G.integer,parse_float=G.F.E.number,parse_constant=G.F.E.number)
        sys.stdout.buffer.write(canon(_audit(q,G))+b"\n");return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_CONDITIONAL_PAIR_MEMBERSHIP"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
