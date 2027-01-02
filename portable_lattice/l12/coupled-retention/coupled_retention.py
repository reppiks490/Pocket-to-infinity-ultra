"""Fixed explicit eligibility-equality coupled roster completion bounds."""
import hashlib,itertools,json,sys,types
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l12/attrition.py': {'bytes': 4857, 'git_blob': '293130072bd9e0c9f5b5d7aa350657fd004d8f83', 'sha256': '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'}, 'portable_lattice/l12/roster-retention-bounds/retention_bounds.py': {'bytes': 6774, 'git_blob': 'c5caab8d4d9447bb38b24e101610223d2df11862', 'sha256': '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'}}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return sha(canon(v).encode("ascii"))
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
buffers={}
try:
    for name,pin in PINS.items():
        with (ROOT/name).open("rb") as f:source=f.read(pin["bytes"]+1)
        if len(source)!=pin["bytes"] or sha(source)!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[name]=source
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l12/roster-retention-bounds/retention_bounds.py"
up=types.ModuleType("_reviewed_l12_retention");up.__file__=str(ROOT/path)
exec(compile(buffers[path],up.__file__,"exec",dont_inherit=True),up.__dict__)
del buffers
MAX_BYTES=524288
MAX_UNKNOWN=8
MAX_GROUPS=16
MAX_OUTPUT=4*1024*1024
MODES=("repeat","by_horizon","continuous")
def coupling(req,ids,waves,states):
    unknown={(i,j) for i,p in enumerate(ids) for j,s in enumerate(states[p]) if s=="U"}
    if len(unknown)>MAX_UNKNOWN:bad("COUPLING_GATE")
    if type(req) is not list or len(req)>MAX_GROUPS:bad("COUPLING_GATE")
    parent={u:u for u in unknown};seen=set();groups=[]
    def find(u):
        while parent[u]!=u:u=parent[u]
        return u
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    for g in req:
        if type(g) is not dict or set(g)!={"group_id","cells"}:bad("COUPLING_GATE")
        ident=g["group_id"]
        if type(ident) is not str or not ident.strip() or len(ident.encode("utf-8"))>128 or ident in seen:bad("COUPLING_GATE")
        seen.add(ident);cells=g["cells"]
        if type(cells) is not list or not 2<=len(cells)<=MAX_UNKNOWN:bad("COUPLING_GATE")
        coords=[]
        for c in cells:
            if type(c) is not dict or set(c)!={"id","wave"} or c["id"] not in ids or c["wave"] not in waves:bad("COUPLING_GATE")
            coord=(ids.index(c["id"]),waves.index(c["wave"]))
            if coord not in unknown or coord in coords:bad("COUPLING_GATE")
            coords.append(coord)
        for v in coords[1:]:union(coords[0],v)
        groups.append(dict(group_id=ident,cells=[dict(id=ids[i],wave=waves[j]) for i,j in sorted(coords)]))
    components={}
    for u in sorted(unknown):components.setdefault(find(u),[]).append(u)
    return [components[k] for k in sorted(components)],sorted(groups,key=lambda x:x["group_id"]),len(unknown)
def outcome(vectors,mode,j):
    n=d=0
    for v in vectors:
        if mode=="repeat":a,b=v[j]=="O",v[j]!="I"
        elif mode=="by_horizon":a,b="O" in v[:j+1],any(t!="I" for t in v[:j+1])
        else:a,b=all(t=="O" for t in v[:j+1]),all(t!="I" for t in v[:j+1])
        n+=a;d+=b
    return n,d
def support_bounds(pairs,n):
    counts=[a for a,b in pairs];eligible=[b for a,b in pairs];ratios=[Fraction(a,b) for a,b in pairs if b]
    return dict(roster_count_bounds=[min(counts),max(counts)],roster_fraction_bounds=[str(Fraction(min(counts),n)),str(Fraction(max(counts),n))] if n else None,eligible_count_bounds=[min(eligible),max(eligible)],eligible_ratio_bounds=[str(min(ratios)),str(max(ratios))] if ratios else None,undefined_eligible_ratio_possible=any(b==0 for a,b in pairs))
def independent_pairs(vectors,mode,j):
    pairs={(0,0)}
    for v in vectors:
        options=up.options(v[:j+1],mode)
        pairs={(a+c,b+d) for a,b in pairs for c,d in options}
    return pairs
def witness(pair,completion):
    return dict(observed_count=pair[0],eligible_count=pair[1],completion=completion)
def metric(pairs,actual,ind,ids):
    if not set(pairs)<=ind:bad("INVARIANT_FAILURE")
    independent=support_bounds(ind,len(ids))
    for k in ("roster_count_bounds","roster_fraction_bounds","eligible_ratio_bounds","undefined_eligible_ratio_possible"):
        if independent[k]!=actual[k]:bad("INVARIANT_FAILURE")
    coupled=support_bounds(pairs,len(ids))
    sorted_pairs=sorted(pairs)
    def choose(key,mode,positive=False):
        candidates=[p for p in sorted_pairs if p[1]] if positive else sorted_pairs
        if not candidates:return None
        target=(min if mode=="min" else max)(candidates,key=key)
        return witness(target,pairs[target])
    coupled["roster_witnesses"]={e:choose(lambda p:p[0],e) for e in ("min","max")}
    coupled["eligible_count_witnesses"]={e:choose(lambda p:p[1],e) for e in ("min","max")}
    coupled["eligible_ratio_witnesses"]={e:choose(lambda p:Fraction(p[0],p[1]),e,True) for e in ("min","max")}
    coupled["undefined_witness"]=witness((0,0),pairs[(0,0)]) if (0,0) in pairs else None
    independent["joint_support_pairs"]=[list(p) for p in sorted(ind)]
    coupled["joint_support_pairs"]=[list(p) for p in sorted_pairs]
    return dict(independent=independent,coupled=coupled,excluded_joint_support_pairs=[list(p) for p in sorted(ind-set(pairs))])
def audit(req):
    if type(req) is not dict or set(req)!={"panel","equality_groups"}:bad()
    A=up.audit(req["panel"])
    ids=A["baseline_roster"];waves=A["selected_waves"];states=A["known_states"]
    components,groups,u=coupling(req["equality_groups"],ids,waves,states)
    patterns=[];expected=1
    for comp in components:
        choices=[("I",)*len(comp)]+list(itertools.product("OM",repeat=len(comp)))
        expected*=len(choices);patterns.append(choices)
    # At most 3^8 full selected completions; constraints are only caller equality.
    if expected>3**MAX_UNKNOWN:bad("INVARIANT_FAILURE")
    all_pairs={(j,m):{} for j in range(len(waves)) for m in MODES}
    count=0
    for combo in itertools.product(*patterns):
        vectors=[list(states[i]) for i in ids]
        for comp,choices in zip(components,combo):
            for (i,j),v in zip(comp,choices):vectors[i][j]=v
        complete={i:"".join(v) for i,v in zip(ids,vectors)}
        count+=1
        for j in range(len(waves)):
            for mode in MODES:
                pair=outcome(vectors,mode,j)
                all_pairs[j,mode].setdefault(pair,complete)
    if count!=expected or not count:bad("INVARIANT_FAILURE")
    known=[states[i] for i in ids]
    horizons=[]
    for j,w in enumerate(waves):
        horizons.append(dict(wave=w,prefix=waves[:j+1],metrics={m:metric(all_pairs[j,m],A["horizons"][j]["metrics"][m],independent_pairs(known,m,j),ids) for m in MODES}))
    result=dict(schema="pocket.lattice.l12.coupled_retention.v1",scope="Explicit counterfactual eligibility equality among nominated genuinely unknown selected cells only; no actual observation, dropout or inferred eligibility.",input_sha256=digest(req),reviewed_independent_retention_sha256=digest(A),baseline_roster=ids,selected_waves=waves,known_states=states,unknown_cell_count=u,equality_groups=groups,eligibility_components=[[dict(id=ids[i],wave=waves[j]) for i,j in comp] for comp in components],independent_completion_count=3**u,coupled_completion_count=count,excluded_completion_count=3**u-count,horizons=horizons,dependency_pins=PINS)
    if len(canon(result).encode("ascii"))>MAX_OUTPUT:bad()
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=up.old._unique,parse_int=up.old._number,parse_float=up.old._number,parse_constant=up.old._number)
        result=audit(req)
    except Refused as e:
        print(canon({"error":str(e)}),file=sys.stderr);return 2
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
