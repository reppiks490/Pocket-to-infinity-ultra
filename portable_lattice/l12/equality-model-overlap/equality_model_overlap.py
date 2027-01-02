"""Exact comparison of two explicit equality-coupling models on one panel universe."""
import hashlib,itertools,json,os,subprocess,sys,tempfile
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l12/attrition.py': {'bytes': 4857, 'git_blob': '293130072bd9e0c9f5b5d7aa350657fd004d8f83', 'sha256': '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'}, 'portable_lattice/l12/coupled-retention/coupled_retention.py': {'bytes': 8367, 'git_blob': '1708ba86e935489b5682d878c6f1c1b19b155a4b', 'sha256': '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'}, 'portable_lattice/l12/cross-horizon-joint/cross_horizon.py': {'bytes': 9990, 'git_blob': '129f8e571948414d27c81c2fa7f38dcda05b23f6', 'sha256': 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'}, 'portable_lattice/l12/roster-retention-bounds/retention_bounds.py': {'bytes': 6774, 'git_blob': 'c5caab8d4d9447bb38b24e101610223d2df11862', 'sha256': '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'}, 'portable_lattice/l12/trajectory-topology/trajectory_topology.py': {'bytes': 14044, 'git_blob': '421dd1385c9dc7f1a3722f5dba8fff9faca64dad', 'sha256': '144a52d273ef84d2ce18c2412f7f587639aedd0d59ef0f65e7c14cc3d1868ca5'}}
MAX_INPUT=1536*1024
MAX_OUT=4*1024*1024
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
def need(x):
    if not x:bad("INVARIANT_FAILURE")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:bad()
        out[k]=v
    return out
def nope(_):bad()
def pin_buffers():
    result={}
    for path,pin in PINS.items():
        f=ROOT/path
        try:
            if f.is_symlink():bad("DEPENDENCY_MISMATCH")
            with f.open("rb") as stream:b=stream.read(pin["bytes"]+1)
        except OSError:bad("DEPENDENCY_MISMATCH")
        if len(b)!=pin["bytes"] or sha(b)!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        result[path]=b
    return result
def actual(root,q,expected):
    p=subprocess.run([sys.executable,"-I","-B",str(root/"portable_lattice/l12/trajectory-topology/trajectory_topology.py")],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=90)
    if p.returncode!=0 or p.stderr or len(p.stdout)>MAX_OUT+1:bad("D_REFUSAL")
    if sha(p.stdout)!=expected:bad("RECEIPT_BINDING")
    out=json.loads(p.stdout)
    need(p.stdout==canon(out)+b"\n" and out["schema"]=="pocket.lattice.l12.trajectory_topology.v1" and out["input_sha256"]==digest(q))
    return out
PROFILE_FIELDS=("observed_cells","eligible_missing_cells","ineligible_cells","observed_runs","eligible_missing_runs","longest_observed_run","longest_eligible_missing_run","return_events","first_return_wave_counts","no_qualifying_return_trajectories")
PARTITION=("both","left_only","right_only","neither")
STATUSES=("joint_satisfying","all_defined_nonsatisfying","undefined")
def profile(rows,h):
    totals=Counter();runs={"O":[],"M":[]};returns=0;first=[0]*h;no_return=0
    for row in rows:
        pre=row[:h];totals.update(pre)
        segments=[];prev=None;index=0
        for state,items in itertools.groupby(pre):
            size=sum(1 for _ in items);segments.append((state,index,size));index+=size
            if state in runs:runs[state].append(size)
        # A return is an O run preceded by exactly M run and earlier O
        # run; I separates eligible segments. Use run tuples, not D state loop.
        positions=[at for j,(state,at,size) in enumerate(segments) if j>=2 and state=="O" and segments[j-1][0]=="M" and segments[j-2][0]=="O"]
        returns+=len(positions)
        if positions:first[positions[0]]+=1
        else:no_return+=1
    need(sum(totals.values())==len(rows)*h and sum(first)+no_return==len(rows))
    return (totals["O"],totals["M"],totals["I"],len(runs["O"]),len(runs["M"]),max(runs["O"],default=0),max(runs["M"],default=0),returns,tuple(first),no_return)
def truth(rows,targets,waves):
    checks=[]
    for t in targets:
        h=waves.index(t["wave"]);mode=t["mode"];n=den=0
        for row in rows:
            sub=row[h:h+1] if mode=="repeat" else row[:h+1]
            if mode=="continuous":n+=all(x=="O" for x in sub);den+=all(x!="I" for x in sub)
            else:n+=any(x=="O" for x in sub);den+=any(x!="I" for x in sub)
        need(n<=den)
        v=Fraction(n) if t["measure"]=="observed_count" else Fraction(den) if t["measure"]=="eligible_count" else Fraction(n,den) if den else None
        if v is None:checks.append(None);continue
        w=Fraction(t["value"]);op=t["op"]
        checks.append({"<":v<w,"<=":v<=w,"==":v==w,">=":v>=w,">":v>w}[op])
    return "undefined" if None in checks else "joint_satisfying" if all(checks) else "all_defined_nonsatisfying"
def audit(req):
    if type(req) is not dict or set(req)!={"left_request","right_request","left_stdout_sha256","right_stdout_sha256"} or len(canon(req))>MAX_INPUT:bad()
    left,right=req["left_request"],req["right_request"]
    if any(type(q) is not dict or set(q)!={"joint_request","joint_stdout_sha256","horizon_wave"} for q in (left,right)):bad()
    jl,jr=left["joint_request"],right["joint_request"]
    a,b=jl["coupled_request"],jr["coupled_request"]
    if canon(a["panel"])!=canon(b["panel"]) or canon(jl["targets"])!=canon(jr["targets"]) or left["horizon_wave"]!=right["horizon_wave"]:bad("MODEL_BINDING")
    buffers=pin_buffers()
    with tempfile.TemporaryDirectory(prefix="l12-equality-overlap-") as tmp:
        root=Path(tmp)
        for path,raw in buffers.items():
            f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
        dl=actual(root,left,req["left_stdout_sha256"]);dr=actual(root,right,req["right_stdout_sha256"])
    p=a["panel"];ids=sorted(p["baseline_roster"]);waves=p["selected_waves"];h=waves.index(left["horizon_wave"])+1
    known={(r["id"],r["wave"]):"O" if r["observed"] else "M" if r["eligible"] else "I" for r in p["records"]}
    base=[[known.get((i,w),"U") for w in waves] for i in ids]
    unknown=[(i,j) for i,row in enumerate(base) for j,v in enumerate(row) if v=="U"]
    need(len(unknown)<=8 and len(ids)<=64 and 1<=len(waves)<=8)
    models=[]
    for m in (a,b):
        clauses=[[(ids.index(c["id"]),waves.index(c["wave"])) for c in g["cells"]] for g in m["equality_groups"]]
        need(all(coord in unknown for c in clauses for coord in c))
        models.append(clauses)
    partitions={k:Counter() for k in PARTITION};profiles=defaultdict(lambda:{k:Counter() for k in PARTITION})
    for vals in itertools.product("OMI",repeat=len(unknown)):
        rows=[row.copy() for row in base]
        for (i,j),v in zip(unknown,vals):rows[i][j]=v
        admissible=[all(len({rows[i][j]!="I" for i,j in c})==1 for c in model) for model in models]
        k="both" if all(admissible) else "left_only" if admissible[0] else "right_only" if admissible[1] else "neither"
        status=truth(rows,jl["targets"],waves);shape=profile(rows,h)
        partitions[k][status]+=1;profiles[shape][k][status]+=1
    N=3**len(unknown);need(sum(sum(v.values()) for v in partitions.values())==N)
    def result(c):return dict(completions=sum(c.values()),**{k:c[k] for k in STATUSES})
    out_part={k:result(c) for k,c in partitions.items()}
    profile_sets=[]
    for D,exclusive in ((dl,"left_only"),(dr,"right_only")):
        want={}
        admitted=set()
        for shape,by in profiles.items():
            total=sum(sum(v.values()) for v in by.values());c=by["both"]+by[exclusive];n=sum(c.values())
            if n:admitted.add(shape)
            want[shape]=(total,n,c["joint_satisfying"],c["all_defined_nonsatisfying"],c["undefined"])
        received={}
        for row in D["topology_distribution"]:
            shape=tuple(tuple(row[k]) if k=="first_return_wave_counts" else row[k] for k in PROFILE_FIELDS)
            need(shape not in received)
            received[shape]=tuple(row[k] for k in ("independent_completions","coupled_completions","joint_satisfying_completions","all_defined_nonsatisfying_completions","undefined_completions"))
        need(received==want)
        c=partitions["both"]+partitions[exclusive];n=sum(c.values());counts=D["completion_counts"]
        need(counts["independent_completion_count"]==N and counts["coupled_completion_count"]==n and counts["joint_satisfying_completion_count"]==c["joint_satisfying"] and counts["all_defined_nonsatisfying_completion_count"]==c["all_defined_nonsatisfying"] and counts["undefined_completion_count"]==c["undefined"] and counts["all_defined_completion_count"]==n-c["undefined"])
        need(D["baseline_roster_count"]==len(ids) and D["unknown_cell_count"]==len(unknown) and D["selected_prefix"]==waves[:h])
        profile_sets.append(admitted)
    A,B=profile_sets;both_actual=sum(bool(by["both"]) for by in profiles.values())
    output=dict(schema="pocket.lattice.l12.equality_model_overlap.v1",scope="Two explicit equality models on identical supplied hypothetical panel universe; no actual eligibility, retention, dropout, assignment, probability, or preference inferred.",left_stdout_sha256=req["left_stdout_sha256"],right_stdout_sha256=req["right_stdout_sha256"],panel_sha256=digest(p),target_sha256=digest(jl["targets"]),horizon_wave=left["horizon_wave"],selected_prefix=waves[:h],roster_count=len(ids),unknown_cell_count=len(unknown),independent_completion_count=N,completion_partition=out_part,left_admissible=out_part["both"]["completions"]+out_part["left_only"]["completions"],right_admissible=out_part["both"]["completions"]+out_part["right_only"]["completions"],union_admissible=N-out_part["neither"]["completions"],same_admissible_completion_set=out_part["left_only"]["completions"]==out_part["right_only"]["completions"]==0,distinct_topology_profile_counts=dict(independent=len(profiles),left=len(A),right=len(B),both_supported=len(A&B),left_only_supported=len(A-B),right_only_supported=len(B-A),actual_shared_completion_profiles=both_actual),dependency_pins=PINS)
    if len(canon(output))>MAX_OUT:bad("OUTPUT_CAP")
    return output
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=nope,parse_float=nope,parse_constant=nope)
        out=audit(req)
    except Refused as x:
        print(canon({"error":str(x)}).decode(),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,RuntimeError,UnicodeError,RecursionError,OverflowError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(canon(out)+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
