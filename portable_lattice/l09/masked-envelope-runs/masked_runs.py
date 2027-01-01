"""Exact masked status runs from one verified declared H envelope report."""
import collections,datetime as dt,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=524288+1024
MAX_OUTPUT=1048576
PINS=(
 ('portable_lattice/l03/grid_coverage.py',5739,'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868'),
 ('portable_lattice/l09/capacity-envelope/envelope.py',9560,'787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89'),
 ('portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py',12731,'9e387e51dad3521b2e50b38f471807972b8550658b9e098c8ed9d483bbc5b512'),
 ('portable_lattice/l09/interval_ledger.py',6380,'8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'),
)
H="portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py"
CLASSES=("unique_on_grid","duplicate_on_grid","missing_on_grid")
STATES=("guaranteed_overload","possible_only_overload","no_overload_possible","unknown")
class Refused(ValueError):pass
class PinError(ValueError):pass
def need(x):
    if not x:raise Refused("INVALID_MASKED_ENVELOPE_RUNS")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
    r={}
    for k,v in xs:need(k not in r);r[k]=v
    return r
def integer(s):
    need(s!="-0" and len(s)<=11);return int(s)
def forbidden(_):raise Refused("INVALID_MASKED_ENVELOPE_RUNS")
def produce(request,pin):
    src=[]
    for rel,n,h in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        src.append((rel,b))
    with tempfile.TemporaryDirectory(prefix="l09-masked-runs-") as tmp:
        root=Path(tmp)
        for rel,b in src:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        p=subprocess.run([sys.executable,"-I","-B",str(root/H)],input=canon(request),capture_output=True,cwd=root,
                         env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=60)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=524288 and sha(p.stdout)==pin)
    r=json.loads(p.stdout);need(canon(r)+b"\n"==p.stdout and r["schema"]=="pocket.lattice.l09.grid_envelope_alignment.v1"
       and r["input_sha256"]==sha(canon(request)) and r["mask"]=="unique_on_grid_only")
    need(all(r[k] is False for k in ("actual_capacity_measured","actual_load_measured","source_completeness_verified","resource_allocation_performed")))
    return r
def seconds(delta):return delta.days*86400+delta.seconds
def cells_direct(q,r):
    g=q["grid"]["request"];a=q["envelope"]["request"];begin=dt.datetime.fromisoformat(g["start"])
    n=seconds(dt.datetime.fromisoformat(g["end"])-begin);step=g["step_seconds"];nb=(n+step-1)//step
    need(0<=n<2**31 and nb<=128 and a["window"]==[0,n] and r["window_duration_seconds"]==n)
    grid=collections.Counter()
    for stamp in g["observations"]:
        t=seconds(dt.datetime.fromisoformat(stamp)-begin)
        if 0<=t<n and t%step==0:grid[t//step]+=1
    bucket_class=[CLASSES[0 if grid[i]==1 else 1 if grid[i]>1 else 2] for i in range(nb)]
    need(r["bucket_counts"]=={c:bucket_class.count(c) for c in CLASSES})
    cuts={0,n};cuts.update(i*step for i in range(nb))
    # Only positive clipped intervals contribute demand breakpoints.
    for x in a["intervals"]:
        lo,hi=max(0,x["start"]),min(n,x["end"])
        if lo<hi:cuts.update((lo,hi))
    for x in a["schedule"]:cuts.update((x["start"],x["end"]))
    cut=sorted(cuts);need(len(cut)-1<=512)
    matrix={c:{s:[0,0] for s in STATES} for c in CLASSES};cells=[]
    for l,h in zip(cut,cut[1:]):
        i=l//step;need(0<=i<nb and l<h<=min(n,(i+1)*step));c=bucket_class[i]
        load=sum(x["weight"] for x in a["intervals"] if x["start"]<=l<x["end"])
        rows=[x for x in a["schedule"] if x["start"]<=l<x["end"]];need(len(rows)<=1)
        cap=None if not rows else dict(min=rows[0]["min_capacity"],max=rows[0]["max_capacity"])
        s=STATES[3] if cap is None else STATES[0 if load>cap["max"] else 1 if load>cap["min"] else 2]
        matrix[c][s][0]+=h-l;matrix[c][s][1]+=(h-l)*load
        cells.append(dict(start_offset_seconds=l,end_offset_seconds=h,bucket_ordinal=i,grid_class=c,
                          envelope_status=s,declared_load=load,capacity_bounds=cap))
    need(cells==r["cells"])
    need(r["cross_partition"]=={c:{s:dict(duration_seconds=v[0],declared_demand_unit_time=str(v[1])) for s,v in matrix[c].items()} for c in CLASSES})
    need(sum(v[0] for x in matrix.values() for v in x.values())==n)
    known=sum(matrix[CLASSES[0]][s][0] for s in STATES[:3])
    need(known==r["unique_on_grid_mask"]["known_duration_seconds"] and
         matrix[CLASSES[0]][STATES[3]][0]==r["unique_on_grid_mask"]["unknown_duration_seconds"])
    return cells,matrix,known
def summarize(cells,possible,thresholds,expected_duration,known):
    # Explicit priority: outside caller mask before envelope status, so
    # a duplicate/missing label never implies unknown/zero capacity.
    def barrier(i):
        if i<0 or i>=len(cells):return "window_edge"
        c=cells[i]
        if c["grid_class"]!="unique_on_grid":return c["grid_class"]
        s=c["envelope_status"]
        if s=="unknown":return "unknown_capacity"
        if s=="no_overload_possible" or (not possible and s=="possible_only_overload"):return s
        return None
    runs=[];i=0
    while i<len(cells):
        if barrier(i) is not None:i+=1;continue
        start=i;l=cells[i]["start_offset_seconds"];end=l
        while i<len(cells) and barrier(i) is None:
            need(cells[i]["start_offset_seconds"]==end);end=cells[i]["end_offset_seconds"];i+=1
        runs.append(dict(start_offset_seconds=l,end_offset_seconds=end,duration_seconds=end-l,
                         left_barrier=barrier(start-1),right_barrier=barrier(i)))
    total=sum(x["duration_seconds"] for x in runs);need(total==expected_duration and total<=known)
    return dict(runs=runs,run_count=len(runs),total_duration_seconds=total,longest_run_seconds=max((x["duration_seconds"] for x in runs),default=0),
        duration_fraction=None if not known else dict(numerator=total,denominator=known),
        thresholds=[dict(minimum_duration_seconds=t,qualifying_run_count=sum(x["duration_seconds"]>=t for x in runs),
                         qualifying_duration_seconds=sum(x["duration_seconds"] for x in runs if x["duration_seconds"]>=t)) for t in thresholds])
def audit(q):
    need(type(q) is dict and set(q)=={"alignment_request","h_stdout_sha256","minimum_duration_seconds"} and len(canon(q))<=MAX_INPUT)
    request=q["alignment_request"];pin=q["h_stdout_sha256"];thresholds=q["minimum_duration_seconds"]
    need(type(request) is dict and len(canon(request))<=524288 and type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
    need(type(thresholds) is list and 1<=len(thresholds)<=8 and all(type(t) is int and 1<=t<=2**31-1 for t in thresholds) and len(set(thresholds))==len(thresholds))
    actual=produce(request,pin);cells,matrix,known=cells_direct(request,actual)
    u=matrix[CLASSES[0]]
    result=dict(schema="pocket.lattice.l09.masked_envelope_runs.v1",request_sha256=sha(canon(q)),h_stdout_sha256=pin,
      window_duration_seconds=actual["window_duration_seconds"],units=actual["units"],known_unique_duration_seconds=known,
      unknown_unique_duration_seconds=u[STATES[3]][0],
      scope_status="known_unique_domain" if known else "no_known_unique_domain",
      cross_partition=actual["cross_partition"],
      guaranteed_runs=summarize(cells,False,thresholds,u[STATES[0]][0],known),
      possible_envelope_runs=summarize(cells,True,thresholds,u[STATES[0]][0]+u[STATES[1]][0],known),
      actual_overload_episode_inferred=False,actual_capacity_measured=False,actual_load_measured=False,actual_resource_allocation_performed=False,
      joint_attainability_inferred=False,source_completeness_verified=False)
    need(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=integer,parse_float=forbidden,parse_constant=forbidden)
        output=canon(audit(req))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_MASKED_ENVELOPE_RUNS"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(output);return 0
if __name__=="__main__":raise SystemExit(main())
