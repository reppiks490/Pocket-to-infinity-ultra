"""Exact explicitly supplied target count intervals across two typed mapping versions."""
import hashlib,itertools,json,math,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l08/common-mass/common_mass.py': {'bytes': 8339, 'git_blob': 'de687403762f7c65f9f3f655e3aa676d326a2b03', 'sha256': '721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f'}, 'portable_lattice/l08/crosswalk.py': {'bytes': 6323, 'git_blob': 'a056da58b33ca8ba78f856244b30877be5b51a52', 'sha256': 'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'}, 'portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py': {'bytes': 7688, 'git_blob': 'd302a35de6059e08e8e03864b4f3f7b5ea82233f', 'sha256': '0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7'}}
SIDES=("before","after")
MAX_MASS=(1<<63)-1
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
def need(ok):
    if not ok:bad("INVARIANT_FAILURE")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
buffers={}
try:
    for path,pin in PINS.items():
        f=ROOT/path
        if f.is_symlink():bad("DEPENDENCY_MISMATCH")
        with f.open("rb") as stream:b=stream.read(pin["bytes"]+1)
        if len(b)!=pin["bytes"] or hashlib.sha256(b).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l08/common-mass/common_mass.py"
C=types.ModuleType("_reviewed_l08_common_mass");C.__file__=str(ROOT/path)
exec(compile(buffers[path],C.__file__,"exec",dont_inherit=True),C.__dict__)
del buffers
KINDS={bool:"boolean",int:"integer",float:"real",str:"string"}
def identity(v):
    kind=KINDS.get(type(v))
    if kind is None:bad("CATEGORY_GATE")
    if type(v) is float and (not math.isfinite(v) or (v==0 and math.copysign(1,v)<0)):bad("CATEGORY_GATE")
    if type(v) is str and len(v.encode("utf-8","strict"))>512:bad("CATEGORY_GATE")
    if type(v) is int and v.bit_length()>2048:bad("CATEGORY_GATE")
    return kind,v
def tag(k):return dict(type=k[0],value=str(k[1]) if k[0]=="integer" else k[1])
def limit(v,cap=MAX_MASS):
    if type(v) is not int or not 0<=v<=cap:bad("INTERVAL_GATE")
    return v
def bounds(values):
    return None if not values else dict(min=min(values),max=max(values))
def audit(req):
    if type(req) is not dict or set(req)!={"common_request","common_receipt_sha256","target_intervals","total_mass_interval"} or len(canon(req))>524288:bad()
    q=req["common_request"];actual=C.audit(q)
    if digest(actual)!=req["common_receipt_sha256"]:bad("RECEIPT_BINDING")
    ranges={identity(x["category"]):(x["lower"],x["upper"]) for x in q["source_bounds"]};keys=sorted(ranges)
    targets=[];maps=[];original=[];intervals=[]
    raw=req["target_intervals"];total=req["total_mass_interval"]
    if type(raw) is not dict or set(raw)!=set(SIDES) or type(total) is not dict or set(total)!={"lower","upper"}:bad("INTERVAL_GATE")
    tlo,thi=limit(total["lower"],6*MAX_MASS),limit(total["upper"],6*MAX_MASS)
    if tlo>thi:bad("INTERVAL_GATE")
    for side in SIDES:
        version=q[side];m={identity(e["source"]):identity(e["target"]) for e in version["mapping"]["edges"]};exact={identity(x["category"]):x["count"] for x in version["target_totals"]}
        if not tlo<=sum(exact.values())<=thi:bad("TOTAL_BINDING")
        supplied=raw[side];allowed={}
        if type(supplied) is not list or len(supplied)!=len(exact):bad("INTERVAL_GATE")
        for x in supplied:
            if type(x) is not dict or set(x)!={"category","lower","upper"}:bad("INTERVAL_GATE")
            k=identity(x["category"]);lo,hi=limit(x["lower"]),limit(x["upper"])
            if k not in exact or k in allowed or not lo<=exact[k]<=hi:bad("INTERVAL_GATE")
            allowed[k]=(lo,hi)
        if set(allowed)!=set(exact):bad("INTERVAL_GATE")
        targets.append(sorted(exact));maps.append(m);original.append(exact);intervals.append(allowed)
    # Exact original marginal sets and interval memberships from the same
    # finite source bound lattice. No candidate source values emitted.
    domains={name:[] for name in ("before_exact","after_exact","joint_exact","before_interval","after_interval","joint_interval")}
    seen=0
    for vector in itertools.product(*(range(ranges[k][0],ranges[k][1]+1) for k in keys)):
        seen+=1;need(seen<=256);mass=sum(vector);projs=[];ex=[];iv=[]
        for i in range(2):
            p={t:0 for t in targets[i]}
            for k,n in zip(keys,vector):p[maps[i][k]]+=n
            need(sum(p.values())==mass)
            projs.append(tuple(p[t] for t in targets[i]));ex.append(p==original[i])
            iv.append(tlo<=mass<=thi and all(lo<=p[k]<=hi for k,(lo,hi) in intervals[i].items()))
        need(all(not a or b for a,b in zip(ex,iv)))
        for mode,flags in (("exact",ex),("interval",iv)):
            for i,side in enumerate(SIDES):
                if flags[i]:domains[side+"_"+mode].append((vector,mass,tuple(projs)))
            if all(flags):domains["joint_"+mode].append((vector,mass,tuple(projs)))
    need(seen==actual["candidate_vector_count"])
    for side in SIDES:need(len(domains[side+"_exact"])==actual["versions"][side]["feasible_vector_count"])
    need(len(domains["joint_exact"])==actual["common_feasible_vector_count"])
    idx={canon(tag(k)):i for i,k in enumerate(keys)}
    for x in actual["source_bounds"]:
        i=idx[canon(x["category"])]
        for prefix,name in (("before","before_exact"),("after","after_exact"),("common","joint_exact")):
            need(bounds([v[0][i] for v in domains[name]])==x[prefix+"_attainable"])
    def summarize(name,rows):
        # Summaries contain typed target labels and aggregate bounds only,
        # not any source coordinate or candidate tuple.
        selected=range(2) if name.startswith("joint") else [SIDES.index(name.split("_")[0])]
        data={}
        for i in selected:
            data[SIDES[i]]=dict(distinct_target_tuple_count=len({v[2][i] for v in rows}),target_bounds=[dict(category=tag(t),attainable=bounds([v[2][i][j] for v in rows])) for j,t in enumerate(targets[i])])
        return dict(vector_count=len(rows),total_mass_bounds=bounds([v[1] for v in rows]),paired_target_tuple_count=len({v[2] for v in rows}) if name.startswith("joint") else None,target_projections=data)
    report={k:summarize(k,v) for k,v in domains.items()}
    new={}
    for side in ("before","after","joint"):
        exact={x[0] for x in domains[side+"_exact"]};interval={x[0] for x in domains[side+"_interval"]}
        need(exact<=interval);new[side]=len(interval-exact)
    result=dict(schema="pocket.lattice.l08.target_interval_reconciliation.v1",scope="Exact mathematical support within caller explicit integer reporting intervals; no automatic relaxation, inferred mapping, latent source vector, actual mass, probability, assignment, recommendation or mutation.",common_receipt_sha256=digest(actual),request_sha256=digest(req),source_bounds_sha256=actual["source_bounds_sha256"],versions={s:actual["versions"][s]["selected_version"] for s in SIDES},candidate_vector_count=seen,declared_total_mass_interval=total,domains=report,newly_admitted_counts=new,exact_joint_feasible=bool(domains["joint_exact"]),interval_joint_feasible=bool(domains["joint_interval"]),dependency_pins=PINS)
    if len(canon(result))+1>262144:bad("OUTPUT_CAP")
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(524289)
        if len(raw)>524288:bad()
        result=audit(C.B.parse(raw))
    except Refused as e:
        print(canon({"error":str(e)}).decode(),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,RuntimeError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(canon(result)+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
