"""Exact anchored pair of motifs on the SAME hypothetical roster trajectory."""
import hashlib,itertools,json,os,subprocess,sys,tempfile
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l12/attrition.py': {'bytes': 4857, 'git_blob': '293130072bd9e0c9f5b5d7aa350657fd004d8f83', 'sha256': '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'}, 'portable_lattice/l12/coupled-retention/coupled_retention.py': {'bytes': 8367, 'git_blob': '1708ba86e935489b5682d878c6f1c1b19b155a4b', 'sha256': '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'}, 'portable_lattice/l12/cross-horizon-joint/cross_horizon.py': {'bytes': 9990, 'git_blob': '129f8e571948414d27c81c2fa7f38dcda05b23f6', 'sha256': 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'}, 'portable_lattice/l12/roster-retention-bounds/retention_bounds.py': {'bytes': 6774, 'git_blob': 'c5caab8d4d9447bb38b24e101610223d2df11862', 'sha256': '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'}, 'portable_lattice/l12/trajectory-topology/trajectory_topology.py': {'bytes': 14044, 'git_blob': '421dd1385c9dc7f1a3722f5dba8fff9faca64dad', 'sha256': '144a52d273ef84d2ce18c2412f7f587639aedd0d59ef0f65e7c14cc3d1868ca5'}}
MAX_INPUT=1024*1024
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
    if type(req) is not dict or set(req)!={"topology_request","topology_stdout_sha256","left_motif","right_motif"} or len(canon(req))>MAX_INPUT:bad()
    q=req["topology_request"]
    if type(q) is not dict or set(q)!={"joint_request","joint_stdout_sha256","horizon_wave"}:bad()
    j=q["joint_request"];coupled=j["coupled_request"];p=coupled["panel"];waves=p["selected_waves"]
    if q["horizon_wave"] not in waves:bad("MOTIF_GATE")
    h=waves.index(q["horizon_wave"])+1
    motifs=[req["left_motif"],req["right_motif"]];windows=[]
    if canon(motifs[0])==canon(motifs[1]):bad("MOTIF_GATE")
    for m in motifs:
        if type(m) is not dict or set(m)!={"start_wave","pattern"} or type(m["start_wave"]) is not str or m["start_wave"] not in waves or type(m["pattern"]) is not str or not 2<=len(m["pattern"])<=4 or any(s not in "OMI" for s in m["pattern"]):bad("MOTIF_GATE")
        start=waves.index(m["start_wave"]);end=start+len(m["pattern"])
        if end>h:bad("MOTIF_GATE")
        windows.append((start,end,m["pattern"]))
    buffers=pin_buffers()
    with tempfile.TemporaryDirectory(prefix="l12-paired-motifs-") as tmp:
        root=Path(tmp)
        for path,raw in buffers.items():
            f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
        D=actual(root,q,req["topology_stdout_sha256"])
    ids=sorted(p["baseline_roster"]);known={(r["id"],r["wave"]):"O" if r["observed"] else "M" if r["eligible"] else "I" for r in p["records"]}
    base=[[known.get((i,w),"U") for w in waves] for i in ids]
    unknown=[(i,k) for i,row in enumerate(base) for k,v in enumerate(row) if v=="U"]
    need(len(unknown)<=8 and len(ids)<=64 and 1<=len(waves)<=8)
    clauses=[[(ids.index(c["id"]),waves.index(c["wave"])) for c in g["cells"]] for g in coupled["equality_groups"]]
    need(all(pos in unknown for group in clauses for pos in group))
    profiles=defaultdict(lambda:[0,0,0,0,0]);motif_rows=defaultdict(lambda:[0,0,0,0,0])
    for vals in itertools.product("OMI",repeat=len(unknown)):
        rows=[row.copy() for row in base]
        for (i,k),v in zip(unknown,vals):rows[i][k]=v
        l=r=both=0
        for row in rows:
            a,b=(tuple(row[start:end])==tuple(pattern) for start,end,pattern in windows)
            l+=a;r+=b;both+=a and b
        need(both<=min(l,r) and l+r-both<=len(ids))
        shape=profile(rows,h);pc=profiles[shape];mc=motif_rows[l,r,both];pc[0]+=1;mc[0]+=1
        if not all(len({rows[i][k]!="I" for i,k in group})==1 for group in clauses):continue
        pc[1]+=1;mc[1]+=1
        status=truth(rows,j["targets"],waves);idx={"joint_satisfying":2,"all_defined_nonsatisfying":3,"undefined":4}[status];pc[idx]+=1;mc[idx]+=1
    # Independent full profile distribution and exact target scope D parity.
    got={}
    for row in D["topology_distribution"]:
        shape=tuple(tuple(row[k]) if k=="first_return_wave_counts" else row[k] for k in PROFILE_FIELDS)
        need(shape not in got)
        got[shape]=[row[k] for k in ("independent_completions","coupled_completions","joint_satisfying_completions","all_defined_nonsatisfying_completions","undefined_completions")]
    need(got==profiles)
    sums=[sum(v[i] for v in motif_rows.values()) for i in range(5)];cnt=D["completion_counts"]
    need(sums==[cnt[k] for k in ("independent_completion_count","coupled_completion_count","joint_satisfying_completion_count","all_defined_nonsatisfying_completion_count","undefined_completion_count")])
    need(sums[0]==3**len(unknown) and sums[1]==sum(sums[2:]) and D["baseline_roster_count"]==len(ids) and D["unknown_cell_count"]==len(unknown) and D["selected_prefix"]==waves[:h])
    dist=[]
    for (l,r,b),v in sorted(motif_rows.items()):
        need(v[0]>=v[1]==sum(v[2:]) and v[0]>0)
        dist.append(dict(left_count=l,right_count=r,both_count=b,either_count=l+r-b,neither_count=len(ids)-l-r+b,independent_completions=v[0],admissible_completions=v[1],joint_satisfying=v[2],all_defined_nonsatisfying=v[3],undefined=v[4],excluded_completions=v[0]-v[1]))
    admissible=[v for v in dist if v["admissible_completions"]]
    need(bool(admissible))
    def bounds(rows):
        return None if not rows else {k:[min(x[k] for x in rows),max(x[k] for x in rows)] for k in ("left_count","right_count","both_count","either_count","neither_count")}
    output=dict(schema="pocket.lattice.l12.paired_trajectory_motifs.v1",scope="Exact fixed motifs within the SAME hypothetical supplied trajectory; no actual eligibility, retention, dropout, observation, inferred identity, selection, rate or probability.",topology_stdout_sha256=req["topology_stdout_sha256"],request_sha256=digest(req),selected_prefix=waves[:h],left_motif=motifs[0],right_motif=motifs[1],roster_count=len(ids),unknown_cell_count=len(unknown),independent_completion_count=sums[0],admissible_completion_count=sums[1],joint_satisfying_completion_count=sums[2],all_defined_nonsatisfying_completion_count=sums[3],undefined_completion_count=sums[4],admissible_bounds=bounds(admissible),joint_satisfying_bounds=bounds([x for x in admissible if x["joint_satisfying"]]),distribution=dist,dependency_pins=PINS)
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
