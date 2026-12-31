"""Exact hypothetical roster run/return topology under caller C conditions."""
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l12/cross-horizon-joint/cross_horizon.py",9990,"b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc"),
    ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
    ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
    ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
)
C=PINS[0][0];B=PINS[1][0]
MAX_INPUT=768*1024
MAX_C_INPUT=512*1024
MAX_OUTPUT=4*1024*1024
MAX_UNKNOWN=8
MAX_PROFILES=6561
MAX_ROSTER=64
MAX_SELECTED=8
PRODUCER_TIMEOUT=30
PROFILE_FIELDS=("observed_cells","eligible_missing_cells","ineligible_cells","observed_runs","eligible_missing_runs","longest_observed_run",
                "longest_eligible_missing_run","return_events","first_return_wave_counts","no_qualifying_return_trajectories")
COUNT_FIELDS=("independent_completions","coupled_completions","joint_satisfying_completions","all_defined_nonsatisfying_completions","undefined_completions")
class PinError(ValueError):pass
def require(ok):
    if not ok:raise ValueError("INVALID_TRAJECTORY_TOPOLOGY")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def _digest(s):require(type(s) is str and len(s)==64 and all(c in "0123456789abcdef" for c in s));return s
def _strict(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def _number(_):raise ValueError("INVALID_TRAJECTORY_TOPOLOGY")
def _pins():
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
            with p.open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=pin:raise PinError("DEPENDENCY_MISMATCH")
        saved.append((rel,b))
    return saved
def _execute(root,entry,req):
    require(entry in (C,B))
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(req),capture_output=True,cwd=root,
                     env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=PRODUCER_TIMEOUT)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
    result=json.loads(p.stdout);require(p.stdout==canon(result)+b"\n")
    return result,sha(p.stdout)
def _actual(req,expected):
    # Preflight complete exact literal closure, then stage only same held
    # bytes and run fixed reviewed C/B CLI. Their nested loaders verify
    # their own reviewed A/root closure. No request-selected path/executable.
    buffers=_pins()
    with tempfile.TemporaryDirectory(prefix="l12-trajectory-topology-") as tmp:
        root=Path(tmp)
        for rel,b in buffers:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        c,cs=_execute(root,C,req);require(cs==expected)
        b,bs=_execute(root,B,req["coupled_request"])
    require(c["schema"]=="pocket.lattice.l12.cross_horizon_joint.v1" and b["schema"]=="pocket.lattice.l12.coupled_retention.v1")
    require(c["request_sha256"]==sha(canon(req)) and b["input_sha256"]==sha(canon(req["coupled_request"])))
    require(c["coupled_retention_stdout_sha256"]==bs and c["reviewed_independent_retention_sha256"]==b["reviewed_independent_retention_sha256"])
    return c,b,cs,bs
def _model(req,b):
    panel=req["coupled_request"]["panel"];ids=sorted(panel["baseline_roster"]);waves=panel["selected_waves"]
    require(ids==b["baseline_roster"] and waves==b["selected_waves"] and len(ids)<=MAX_ROSTER and 1<=len(waves)<=MAX_SELECTED)
    known={(x["id"],x["wave"]):"O" if x["observed"] else "M" if x["eligible"] else "I" for x in panel["records"]}
    base=[[known.get((i,w),"U") for w in waves] for i in ids]
    require({i:"".join(r) for i,r in zip(ids,base)}==b["known_states"])
    unknown=[(i,j) for i,r in enumerate(base) for j,s in enumerate(r) if s=="U"]
    require(len(unknown)==b["unknown_cell_count"]<=MAX_UNKNOWN and 3**len(unknown)==b["independent_completion_count"])
    groups=[[(ids.index(x["id"]),waves.index(x["wave"])) for x in group["cells"]] for group in req["coupled_request"]["equality_groups"]]
    require(len(groups)<=16 and all(coord in unknown for g in groups for coord in g))
    return ids,waves,base,unknown,groups
def _targets(req,waves,c):
    raw=req["targets"];actual=c["target_results"]
    require(len(raw)==len(actual) and 2<=len(raw)<=4)
    targets=[]
    for t,a in zip(raw,actual):
        h=waves.index(t["wave"]);mode=t["mode"];kind=t["measure"];op=t["op"];value=Fraction(t["value"])
        require(all(t[k]==a[k] for k in ("wave","mode","measure","op")) and str(value)==a["value"])
        targets.append((h,mode,kind,op,value))
    return targets
def _pair(rows,h,mode):
    # Independent set construction across selected prefix. Each member in
    # a repeated/all/any observed set must be in its corresponding eligible set.
    prefix=[h] if mode=="repeat" else list(range(h+1))
    observations=[{i for i,r in enumerate(rows) if r[j]=="O"} for j in prefix]
    eligibility=[{i for i,r in enumerate(rows) if r[j]!="I"} for j in prefix]
    if mode=="continuous":o=set.intersection(*observations);e=set.intersection(*eligibility)
    else:o=set.union(*observations);e=set.union(*eligibility)
    require(o<=e)
    return len(o),len(e)
def _value(pair,kind):
    n,d=pair
    return Fraction(n) if kind=="observed_count" else Fraction(d) if kind=="eligible_count" else Fraction(n,d) if d else None
def _compare(x,op,y):
    if x is None:return None
    return {"<":x<y,"<=":x<=y,"==":x==y,">=":x>=y,">":x>y}[op]
def _shape(rows,h):
    # Prefix length h inclusive ordinal+1; each O/M run stays within one
    # trajectory, I breaks eligibility; selected adjacency only, no fill-in of unselected waves.
    totals=Counter();oruns=mruns=maxo=maxm=returns=0;first=[0]*h;noreturn=0
    for row in rows:
        prior=None;run=0;prior_O=False;first_at=None
        for j,s in enumerate(row[:h]):
            totals[s]+=1
            if s==prior:run+=1
            else:
                run=1
                if s=="O":oruns+=1
                elif s=="M":mruns+=1
            if s=="I":prior_O=False
            elif s=="O":
                if prior=="M" and prior_O:
                    returns+=1
                    if first_at is None:first_at=j
                prior_O=True
                maxo=max(maxo,run)
            elif s=="M":maxm=max(maxm,run)
            else:raise ValueError("INVALID_TRAJECTORY_TOPOLOGY")
            prior=s
        if first_at is None:noreturn+=1
        else:first[first_at]+=1
    require(totals["O"]+totals["M"]+totals["I"]==len(rows)*h)
    require(sum(first)+noreturn==len(rows) and sum(first)<=returns)
    return (totals["O"],totals["M"],totals["I"],oruns,mruns,maxo,maxm,returns,tuple(first),noreturn)

def audit(req):
    require(type(req) is dict and set(req)=={"joint_request","joint_stdout_sha256","horizon_wave"} and len(canon(req))<=MAX_INPUT)
    joint=req["joint_request"];require(type(joint) is dict and set(joint)=={"coupled_request","targets"} and len(canon(joint))<=MAX_C_INPUT)
    expected=_digest(req["joint_stdout_sha256"]);horizon=req["horizon_wave"];require(type(horizon) is str)
    c,b,cs,bs=_actual(joint,expected)
    ids,waves,base,unknown,groups=_model(joint,b)
    require(horizon in waves);h=waves.index(horizon)+1
    targets=_targets(joint,waves,c)
    independent=[set() for _ in targets];coupled=[set() for _ in targets]
    vectors=Counter();profiles=defaultdict(lambda:[0,0,0,0,0])
    for values in itertools.product("OMI",repeat=len(unknown)):
        rows=[r.copy() for r in base]
        for (i,j),s in zip(unknown,values):rows[i][j]=s
        shape=_shape(rows,h);counts=profiles[shape];counts[0]+=1
        vector=tuple(_pair(rows,t[0],t[1]) for t in targets)
        for i,p in enumerate(vector):independent[i].add(p)
        if any(len({rows[i][j]!="I" for i,j in group})!=1 for group in groups):continue
        counts[1]+=1;vectors[vector]+=1
        for i,p in enumerate(vector):coupled[i].add(p)
        vals=[_value(p,t[2]) for p,t in zip(vector,targets)]
        truth=[_compare(v,t[3],t[4]) for v,t in zip(vals,targets)]
        if None in truth:counts[4]+=1
        elif all(truth):counts[2]+=1
        else:counts[3]+=1
    require(len(profiles)<=MAX_PROFILES and sum(vectors.values())==b["coupled_completion_count"])
    # Reconcile every C vector and exact target outcome, including null
    # ratio on zero eligible denominator. Reconstruct marginal supports
    # and own-defined/all-defined counts against C and actual B.
    actual_vectors=[];per=[dict(defined=0,satisfying=0,all_defined_satisfying=0) for _ in targets]
    satisfying=all_defined=0
    for vector,count in sorted(vectors.items()):
        vals=[_value(p,t[2]) for p,t in zip(vector,targets)]
        truth=[_compare(v,t[3],t[4]) for v,t in zip(vals,targets)]
        defined=None not in truth;sat=all(truth) if defined else None
        all_defined+=count if defined else 0;satisfying+=count if sat else 0
        for p,t in zip(per,truth):
            p["defined"]+=count if t is not None else 0
            p["satisfying"]+=count if t else 0
            p["all_defined_satisfying"]+=count if defined and t else 0
        actual_vectors.append(dict(observed_eligible_pairs=[list(x) for x in vector],completion_count=count,
                                   target_values=[None if v is None else str(v) for v in vals],
                                   constraint_results=truth,conjunction_satisfied=sat))
    require(actual_vectors==c["joint_vectors"])
    total=b["coupled_completion_count"]
    for t,I,J,p,a in zip(targets,independent,coupled,per,c["target_results"]):
        metric=b["horizons"][t[0]]["metrics"][t[1]]
        left=[list(x) for x in sorted(I)];right=[list(x) for x in sorted(J)]
        require(left==metric["independent"]["joint_support_pairs"]==a["independent_observed_eligible_support"])
        require(right==metric["coupled"]["joint_support_pairs"]==a["coupled_observed_eligible_support"])
        require(metric["excluded_joint_support_pairs"]==[list(x) for x in sorted(I-J)])
        require(a["defined_completion_count"]==p["defined"] and a["undefined_completion_count"]==total-p["defined"])
        require(a["satisfying_defined_completion_count"]==p["satisfying"] and a["satisfying_all_defined_completion_count"]==p["all_defined_satisfying"])
    require(c["baseline_roster_count"]==len(ids) and c["unknown_cell_count"]==len(unknown))
    require(c["independent_completion_count"]==b["independent_completion_count"] and c["coupled_completion_count"]==total)
    require(c["all_defined_completion_count"]==all_defined and c["joint_satisfying_completion_count"]==satisfying)
    require(c["all_defined_nonsatisfying_completion_count"]==all_defined-satisfying and c["undefined_completion_count"]==total-all_defined)
    require(c["classification"]==("feasible" if satisfying else "infeasible" if all_defined else "undefined_only"))
    require(c["all_individually_attainable_among_all_defined_but_jointly_impossible"]==bool(all_defined and not satisfying and all(p["all_defined_satisfying"] for p in per)))
    require(c["each_target_individually_attainable_in_own_defined_scope"]==all(p["satisfying"]>0 for p in per))
    distribution=[]
    for shape,counts in sorted(profiles.items()):
        x,i,y,z,u=counts;require(x>0 and 0<=i<=x and i==y+z+u)
        row=dict(zip(PROFILE_FIELDS,shape),**dict(zip(COUNT_FIELDS,counts)))
        row["first_return_wave_counts"]=list(row["first_return_wave_counts"])
        distribution.append(row)
    totals=[sum(row[k] for row in distribution) for k in COUNT_FIELDS]
    require(totals==[b["independent_completion_count"],total,satisfying,all_defined-satisfying,total-all_defined])
    result=dict(schema="pocket.lattice.l12.trajectory_topology.v1",
        scope="Hypothetical full supplied roster completions only; consecutive means adjacent selected waves, no actual observations, probability, eligibility inference or permanent dropout.",
        input_sha256=sha(canon(req)),joint_stdout_sha256=cs,coupled_retention_stdout_sha256=bs,
        joint_request_sha256=c["request_sha256"],horizon_wave=horizon,selected_prefix=waves[:h],baseline_roster_count=len(ids),
        unknown_cell_count=len(unknown),joint_classification=c["classification"],
        completion_counts={k:c[k] for k in ("independent_completion_count","coupled_completion_count","all_defined_completion_count","joint_satisfying_completion_count","all_defined_nonsatisfying_completion_count","undefined_completion_count")},
        topology_distribution=distribution,actual_eligibility_inferred=False,actual_return_inferred=False,source_completeness_verified=False)
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_strict,parse_int=_number,parse_float=_number,parse_constant=_number)
        sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_TRAJECTORY_TOPOLOGY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
