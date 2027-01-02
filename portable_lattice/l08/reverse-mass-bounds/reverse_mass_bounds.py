"""L08-V3-B: exact attainable conditional integer mass intervals, no inversion."""
from __future__ import annotations
import hashlib
import json
import pathlib
import sys
import types

PINNED_SHA="c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee"
PINNED_BYTES=6323
MAX_INPUT_BYTES=1024*1024
MAX_OUTPUT_BYTES=4*1024*1024
MAX_CATEGORIES=128
MAX_EDGES=1024
MAX_MASS=(1<<63)-1
_PINNED=None

def _pinned_dependency(*,check_disk=False):
    """Exact literal sibling bytes verified before any compile, no pyc/import path."""
    global _PINNED
    if _PINNED is not None and not check_disk:return _PINNED
    path=pathlib.Path(__file__).resolve().parent.parent/"crosswalk.py"
    try:
        if path.is_symlink():raise ValueError("Pinned dependency must be literal.")
        with path.open("rb") as f:raw=f.read(PINNED_BYTES+1)
    except OSError:raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=PINNED_BYTES or hashlib.sha256(raw).hexdigest()!=PINNED_SHA:
        raise ValueError("Pinned dependency mismatch.")
    if _PINNED is None:
        module=types.ModuleType("_pocket_l08_exact_pinned")
        module.__file__=str(path)
        exec(compile(raw,str(path),"exec",dont_inherit=True),module.__dict__)
        _PINNED=module
    return _PINNED

def encode(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")

def _tag(key):
    kind,value=key
    return {"type":kind,"value":str(value) if kind=="integer" else value}

def _mass(x):
    if type(x) is not int or not 0<=x<=MAX_MASS:raise ValueError("Invalid mass bound.")
    return x

def _witness(total,limits,index=None,value=None):
    """One deterministic hypothetical witness vector, not an estimate or choice."""
    result=[lo for lo,_ in limits]
    if index is not None:
        if not limits[index][0]<=value<=limits[index][1]:raise ValueError("Witness endpoint invalid.")
        result[index]=value
    remaining=total-sum(result)
    if remaining<0:raise ValueError("Witness infeasible.")
    for i,(_,hi) in enumerate(limits):
        if i==index:continue
        n=min(hi-result[i],remaining)
        result[i]+=n;remaining-=n
    if remaining or sum(result)!=total or any(not lo<=n<=hi for n,(lo,hi) in zip(result,limits)):
        raise ValueError("Witness conservation failure.")
    return result

def audit(request):
    p=_pinned_dependency(check_disk=True)
    p._keys(request,{"mapping","target_totals","source_bounds"})
    spec=request["mapping"]
    p._keys(spec,{"source_vocab","target_vocab","selected_version","cardinality","edges"})
    if spec["cardinality"]!="many_to_one":raise ValueError("Explicit many-to-one required.")
    for k in ("source_vocab","target_vocab"):
        if type(spec[k]) is not list or not 1<=len(spec[k])<=MAX_CATEGORIES:
            raise ValueError("Vocabulary cap.")
    src=p._vocab(spec["source_vocab"]);dst=p._vocab(spec["target_vocab"])
    version=p._version(spec["selected_version"]);edges=spec["edges"]
    if type(edges) is not list or not 1<=len(edges)<=MAX_EDGES:raise ValueError("Edge cap.")
    for e in edges:
        p._keys(e,{"source","target","version"})
        if p._version(e["version"])!=version:raise ValueError("Unexpected version.")
        p._typed(e["source"]);p._typed(e["target"])
    totals={};bounds={}
    trows=request["target_totals"];srows=request["source_bounds"]
    if type(trows) is not list or len(trows)!=len(dst) or type(srows) is not list or len(srows)!=len(src):
        raise ValueError("Explicit entire domain required.")
    for r in trows:
        p._keys(r,{"category","count"});k=p._typed(r["category"])
        if k not in dst or k in totals:raise ValueError("Unknown or duplicate target count.")
        totals[k]=_mass(r["count"])
    for r in srows:
        p._keys(r,{"category","lower","upper"});k=p._typed(r["category"])
        if k not in src or k in bounds:raise ValueError("Unknown or duplicate source bound.")
        lo,hi=_mass(r["lower"]),_mass(r["upper"])
        if lo>hi:raise ValueError("Reversed bound.")
        bounds[k]=(lo,hi)
    if set(totals)!=dst or set(bounds)!=src:raise ValueError("Unallocated domain.")
    if len(encode(request))>MAX_INPUT_BYTES:raise ValueError("Input cap.")
    reviewed=p.audit(spec)
    if not reviewed["valid"] or not reviewed["selected_version_present"]:
        raise ValueError("Selected crosswalk invalid.")
    maps={}
    for e in edges:
        a,b=p._typed(e["source"]),p._typed(e["target"])
        if a not in src or b not in dst or a in maps:raise ValueError("Invalid validated projection.")
        maps[a]=b
    if set(maps)!=src or set(maps.values())!=dst:raise ValueError("Coverage inconsistency.")
    groups=[];all_feasible=True
    for target in sorted(dst):
        members=sorted(k for k in src if maps[k]==target)
        limits=[bounds[k] for k in members];total=totals[target]
        slo,shi=sum(lo for lo,_ in limits),sum(hi for _,hi in limits)
        feasible=slo<=total<=shi
        all_feasible &= feasible
        reason=None if feasible else ("target_below_sum_lower" if total<slo else "target_above_sum_upper")
        record=dict(target=_tag(target),target_total=total,sum_lower=slo,sum_upper=shi,
                    group_feasible=feasible,infeasible_reason=reason,structural_collision=len(members)>1,
                    sources=[dict(category=_tag(k),declared_lower=lo,declared_upper=hi) for k,(lo,hi) in zip(members,limits)])
        groups.append((record,limits))
    # Marginal bounds are globally attainable only if ALL disjoint groups
    # satisfy their constraints. Withhold all witnesses if any infeasible.
    if all_feasible:
        for group,limits in groups:
            total=group["target_total"];slo=group["sum_lower"];shi=group["sum_upper"]
            group["baseline_hypothetical_assignment"]=_witness(total,limits)
            for i,x in enumerate(group["sources"]):
                lo,hi=limits[i]
                lower=max(lo,total-(shi-hi))
                upper=min(hi,total-(slo-lo))
                if lower>upper:raise ValueError("Endpoint inconsistency.")
                x.update(feasible_lower=lower,feasible_upper=upper,
                         lower_assignment=_witness(total,limits,i,lower),
                         upper_assignment=_witness(total,limits,i,upper))
    out=dict(schema="pocket-lattice-l08-v3-b/1",selected_version=version,cardinality="many_to_one",
             pinned_audit_sha256=PINNED_SHA,selected_mapping_audit_sha256=hashlib.sha256(encode(reviewed)).hexdigest(),
             globally_feasible=all_feasible,mapping_structurally_invertible=all(not g["structural_collision"] for g,_ in groups),source_count=len(src),target_count=len(dst),
             total_target_mass=sum(totals.values()),witnesses_are_hypothetical=True,
             groups=[record for record,_ in groups])
    if len(encode(out))>MAX_OUTPUT_BYTES:raise ValueError("Output cap.")
    return out

def parse(raw):
    if len(raw)>MAX_INPUT_BYTES:raise ValueError("Input cap.")
    p=_pinned_dependency(check_disk=True)
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=p._unique,parse_int=p._parse_int,
                      parse_float=p._parse_float,parse_constant=p._nonfinite)
def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected arguments.")
        out=audit(parse(sys.stdin.buffer.read(MAX_INPUT_BYTES+1)))
        sys.stdout.buffer.write(encode(out)+b"\n");return 0
    except (ValueError,TypeError,OverflowError,RecursionError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
