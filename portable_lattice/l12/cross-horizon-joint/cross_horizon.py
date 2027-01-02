"""Fixed cross-horizon joint support of explicit hypothetical panel targets."""
import hashlib,itertools,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=524288
MAX_OUTPUT=4*1024*1024
MAX_TARGETS=4
MAX_UNKNOWN=8
PINS=(
    ("portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"),
    ("portable_lattice/l12/roster-retention-bounds/retention_bounds.py",6774,"9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48"),
    ("portable_lattice/l12/coupled-retention/coupled_retention.py",8367,"303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df"),
)
ENTRY="portable_lattice/l12/coupled-retention/coupled_retention.py"
MEASURES={"observed_count","eligible_count","eligible_ratio"}
MODES={"repeat","by_horizon","continuous"}
OPS={"<","<=","==",">=",">"}
RATIONAL=re.compile(r"-?(?:0|[1-9][0-9]{0,9})(?:/[1-9][0-9]{0,9})?\Z")
class Refused(ValueError):pass
class PinError(ValueError):pass
def need(x):
    if not x:raise Refused("INVALID_CROSS_HORIZON_JOINT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out
def number(_):raise Refused("INVALID_CROSS_HORIZON_JOINT")
def pins():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def producer(q):
    files=pins()
    with tempfile.TemporaryDirectory(prefix="l12-cross-horizon-") as tmp:
        root=Path(tmp)
        for f,b in files:
            path=root/f;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=canon(q),capture_output=True,
                         cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=MAX_OUTPUT+1)
    r=json.loads(p.stdout)
    need(r["schema"]=="pocket.lattice.l12.coupled_retention.v1" and r["input_sha256"]==sha(canon(q)))
    return r,sha(p.stdout)
def parse_targets(raw,waves):
    need(type(raw) is list and 2<=len(raw)<=MAX_TARGETS)
    seen=set();out=[]
    for t in raw:
        need(type(t) is dict and set(t)=={"wave","mode","measure","op","value"})
        w,m,measure,op,v=(t[k] for k in ("wave","mode","measure","op","value"))
        need(type(w) is str and type(m) is str and w in waves and m in MODES and (w,m) not in seen
             and type(measure) is str and measure in MEASURES and type(op) is str and op in OPS
             and type(v) is str and RATIONAL.fullmatch(v) is not None)
        n,_,d=v.partition("/");n=int(n);d=int(d) if d else 1
        need(abs(n)<=10**9 and 1<=d<=10**9)
        value=Fraction(n,d);need(measure=="eligible_ratio" or value.denominator==1)
        seen.add((w,m));out.append((waves.index(w),m,measure,op,value))
    return out
def outcome(states,h,mode):
    n=d=0
    for v in states:
        if mode=="repeat":obs,eligible=v[h]=="O",v[h]!="I"
        elif mode=="by_horizon":obs,eligible="O" in v[:h+1], any(x!="I" for x in v[:h+1])
        else:obs,eligible=all(x=="O" for x in v[:h+1]),all(x!="I" for x in v[:h+1])
        n+=obs;d+=eligible
    need(0<=n<=d<=len(states))
    return n,d
def enumerate_vectors(q,B,targets):
    panel=q["panel"];ids=sorted(panel["baseline_roster"]);waves=panel["selected_waves"]
    need(ids==B["baseline_roster"] and waves==B["selected_waves"])
    known={(r["id"],r["wave"]):"O" if r["observed"] else "M" if r["eligible"] else "I" for r in panel["records"]}
    base=[[known.get((i,w),"U") for w in waves] for i in ids]
    need({i:"".join(v) for i,v in zip(ids,base)}==B["known_states"])
    unknown=[(i,j) for i,v in enumerate(base) for j,x in enumerate(v) if x=="U"]
    need(len(unknown)==B["unknown_cell_count"]<=MAX_UNKNOWN and 3**len(unknown)==B["independent_completion_count"])
    # Distinct from B's component product: raw O/M/I Cartesian full assignments,
    # evaluate the caller's original equality clauses directly as booleans.
    groups=[[(ids.index(x["id"]),waves.index(x["wave"])) for x in g["cells"]] for g in q["equality_groups"]]
    need(all(coord in unknown for g in groups for coord in g))
    independent=[set() for _ in targets];coupled=[set() for _ in targets];vectors=Counter()
    for values in itertools.product("OMI",repeat=len(unknown)):
        states=[v[:] for v in base]
        for (i,j),v in zip(unknown,values):states[i][j]=v
        vector=tuple(outcome(states,t[0],t[1]) for t in targets)
        for k,pair in enumerate(vector):independent[k].add(pair)
        if all(len({states[i][j]!="I" for i,j in g})==1 for g in groups):
            vectors[vector]+=1
            for k,pair in enumerate(vector):coupled[k].add(pair)
    need(sum(vectors.values())==B["coupled_completion_count"] and bool(vectors))
    for t,I,J in zip(targets,independent,coupled):
        h,mode,*_=t
        metric=B["horizons"][h]["metrics"][mode]
        need(metric["independent"]["joint_support_pairs"]==[list(p) for p in sorted(I)]
             and metric["coupled"]["joint_support_pairs"]==[list(p) for p in sorted(J)]
             and metric["excluded_joint_support_pairs"]==[list(p) for p in sorted(I-J)])
    return vectors,independent,coupled
def measure(pair,kind):
    n,d=pair
    return Fraction(n) if kind=="observed_count" else Fraction(d) if kind=="eligible_count" else Fraction(n,d) if d else None
def compare(x,op,y):
    if x is None:return None
    return {"<":x<y,"<=":x<=y,"==":x==y,">=":x>=y,">":x>y}[op]
def audit(q):
    need(type(q) is dict and set(q)=={"coupled_request","targets"} and len(canon(q))<=MAX_INPUT)
    B,receipt=producer(q["coupled_request"]);waves=B["selected_waves"]
    targets=parse_targets(q["targets"],waves)
    vectors,I,J=enumerate_vectors(q["coupled_request"],B,targets)
    result_rows=[];joint=all_defined=0
    per=[dict(defined=0,satisfying=0,all_defined_satisfying=0) for _ in targets]
    for vector,count in sorted(vectors.items()):
        vals=[measure(pair,t[2]) for pair,t in zip(vector,targets)]
        conditions=[compare(x,t[3],t[4]) for x,t in zip(vals,targets)]
        defined=all(x is not None for x in conditions)
        sat=all(conditions) if defined else None
        all_defined+=count if defined else 0;joint+=count if sat else 0
        for p,c in zip(per,conditions):
            p["defined"]+=count if c is not None else 0
            p["satisfying"]+=count if c else 0
            p["all_defined_satisfying"]+=count if defined and c else 0
        result_rows.append(dict(observed_eligible_pairs=[list(x) for x in vector],completion_count=count,
                                target_values=[None if x is None else str(x) for x in vals],constraint_results=conditions,conjunction_satisfied=sat))
    total=B["coupled_completion_count"];summaries=[]
    for t,ii,jj,p in zip(targets,I,J,per):
        h,mode,measure_kind,op,value=t
        summaries.append(dict(wave=waves[h],mode=mode,measure=measure_kind,op=op,value=str(value),
            independent_observed_eligible_support=[list(x) for x in sorted(ii)],coupled_observed_eligible_support=[list(x) for x in sorted(jj)],
            defined_completion_count=p["defined"],undefined_completion_count=total-p["defined"],
            satisfying_defined_completion_count=p["satisfying"],satisfying_all_defined_completion_count=p["all_defined_satisfying"]))
    need(0<=joint<=all_defined<=total and all(joint<=p["all_defined_satisfying"]<=p["satisfying"]<=p["defined"]<=total for p in per))
    report=dict(schema="pocket.lattice.l12.cross_horizon_joint.v1",
        scope="Exact hypothetical full selected-wave completions under supplied explicit eligibility equality only. Counts are combinatorial, not probabilities, actual eligibility, observed retention or dropout.",
        coupled_retention_stdout_sha256=receipt,reviewed_independent_retention_sha256=B["reviewed_independent_retention_sha256"],
        request_sha256=sha(canon(q)),baseline_roster_count=len(B["baseline_roster"]),unknown_cell_count=B["unknown_cell_count"],
        independent_completion_count=B["independent_completion_count"],coupled_completion_count=total,
        all_defined_completion_count=all_defined,undefined_completion_count=total-all_defined,joint_satisfying_completion_count=joint,
        all_defined_nonsatisfying_completion_count=all_defined-joint,
        classification="feasible" if joint else "infeasible" if all_defined else "undefined_only",
        all_individually_attainable_among_all_defined_but_jointly_impossible=bool(all_defined and not joint and all(p["all_defined_satisfying"] for p in per)),
        each_target_individually_attainable_in_own_defined_scope=all(p["satisfying"]>0 for p in per),
        target_results=summaries,joint_vectors=result_rows,actual_eligibility_inferred=False,source_completeness_verified=False)
    need(len(canon(report))+1<=MAX_OUTPUT)
    return report
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=number)
        out=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_CROSS_HORIZON_JOINT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
