"""Fixed partial identification of repeat observation over a declared baseline roster."""
import hashlib,json,sys,types
from fractions import Fraction
from pathlib import Path
DEPENDENCY=Path(__file__).resolve().parent.parent/"attrition.py"
PIN="036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"
try:
    with DEPENDENCY.open("rb") as f:source=f.read(65537)
    if len(source)>65536 or hashlib.sha256(source).hexdigest()!=PIN:raise ValueError()
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
old=types.ModuleType("reviewed_attrition");old.__file__=str(DEPENDENCY)
exec(compile(source,str(DEPENDENCY),"exec",dont_inherit=True),old.__dict__)
del source
MAX_BYTES=524288
MAX_ROSTER=64
MAX_WAVES=16
MAX_SELECTED=8
MAX_OUTPUT=4*1024*1024
MODES=("repeat","by_horizon","continuous")
Z,F,S=(0,0),(0,1),(1,1)
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode("ascii")).hexdigest()
def fail():raise ValueError("INVALID_INPUT")
def options(vector,mode):
    """At most three reachable per-ID (observed,eligible) states, with a representative completion."""
    states={(1,1) if mode=="continuous" else (0,0):""}
    for current in vector:
        nxt={}
        for (n,d),path in sorted(states.items()):
            for state in "OMI" if current=="U" else current:
                a,b=int(state=="O"),int(state!="I")
                if mode=="repeat":pair=(a,b)
                elif mode=="by_horizon":pair=(int(bool(n or a)),int(bool(d or b)))
                else:pair=(n*a,d*b)
                nxt.setdefault(pair,path+state)
        states=nxt
    return states
def witness(ids,choices,local):
    n=sum(p[0] for p in choices);d=sum(p[1] for p in choices)
    return dict(observed_count=n,eligible_count=d,completion={i:local[j][p] for j,(i,p) in enumerate(zip(ids,choices))})
def metric(ids,vectors,mode):
    local=[options(v,mode) for v in vectors]
    def choose(order):return [next(p for p in order if p in x) for x in local]
    lo=choose((F,Z,S));hi=choose((S,Z,F))
    lo_w=witness(ids,lo,local);hi_w=witness(ids,hi,local)
    # Increasing failure counts never raises ratio; adding success never lowers it.
    # Prefer failure>zero>success for lower ratio; success>zero>failure for upper.
    # If preferred denominator is zero, the only available nonzero type is success
    # for the lower bound, or failure for the upper bound, making ratio 1 or 0.
    def defined(choices,needed):
        if sum(p[1] for p in choices):return witness(ids,choices,local)
        for i,x in enumerate(local):
            if needed in x:
                q=choices.copy();q[i]=needed;return witness(ids,q,local)
        return None
    rlo,rhi=defined(lo,S),defined(hi,F)
    if (rlo is None)!=(rhi is None):fail()
    undefined=all(Z in x for x in local)
    dw=witness(ids,[Z]*len(ids),local) if undefined else None
    n=len(ids)
    count_bounds=[lo_w["observed_count"],hi_w["observed_count"]]
    frac=[str(Fraction(c,n)) for c in count_bounds] if n else None
    ratio=[str(Fraction(w["observed_count"],w["eligible_count"])) for w in (rlo,rhi)] if rlo is not None else None
    return dict(roster_count_bounds=count_bounds,roster_fraction_bounds=frac,roster_witnesses={"min":lo_w,"max":hi_w},eligible_ratio_bounds=ratio,eligible_ratio_witnesses={"min":rlo,"max":rhi},undefined_eligible_ratio_possible=undefined,undefined_witness=dw)
def audit(req):
    if type(req) is not dict or set(req)!={"baseline_roster","later_waves","selected_waves","records"}:fail()
    ids,waves,selected,records=(req[k] for k in ("baseline_roster","later_waves","selected_waves","records"))
    if type(ids) is not list or len(ids)>MAX_ROSTER or type(waves) is not list or not 1<=len(waves)<=MAX_WAVES or type(selected) is not list or not 1<=len(selected)<=MAX_SELECTED or type(records) is not list or len(records)>MAX_ROSTER*MAX_WAVES:fail()
    ids=[old._label(i) for i in ids];waves=[old._label(w) for w in waves];selected=[old._label(w) for w in selected]
    if len(set(ids))!=len(ids) or len(set(waves))!=len(waves) or len(set(selected))!=len(selected) or any(w not in waves for w in selected):fail()
    if [waves.index(w) for w in selected]!=sorted(waves.index(w) for w in selected):fail()
    ids=sorted(ids)
    original=old.audit({"waves":waves,"records":records})
    if any(r["id"] not in ids for r in records):fail()
    lookup={(r["id"],r["wave"]):"O" if r["observed"] else "M" if r["eligible"] else "I" for r in records}
    reported={r["id"] for r in records}
    if len(lookup)!=len(records) or original["counts"]["reported_records"]!=len(records) or original["counts"]["ids"]!=len(reported):fail()
    states={i:"".join(lookup.get((i,w),"U") for w in selected) for i in ids}
    # Cross-check state totals against original audit plus never-reported roster IDs.
    for j,w in enumerate(selected):
        counts={s:sum(v[j]==s for v in states.values()) for s in "OMIU"}
        ref=original["waves"][waves.index(w)]["counts"]
        if counts!={"O":ref["eligible_observed"],"M":ref["eligible_missing"],"I":ref["ineligible"],"U":ref["unknown"]+len(ids)-len(reported)}:fail()
    horizons=[]
    for j,w in enumerate(selected):
        vectors=[states[i][:j+1] for i in ids]
        horizons.append(dict(wave=w,prefix=selected[:j+1],metrics={mode:metric(ids,vectors,mode) for mode in MODES}))
    result=dict(schema="pocket.lattice.l12.roster_retention_bounds.v1",scope="Counterfactual completion bounds over explicit declared baseline roster, never actual dropout, inferred eligibility, missingness mechanism or source completeness.",input_sha256=digest(req),reviewed_attrition_sha256=PIN,original_audit_sha256=digest(original),baseline_roster=ids,baseline_roster_count=len(ids),selected_waves=selected,known_states=states,state_legend={"O":"eligible_observed","M":"eligible_missing","I":"ineligible","U":"unreported_unknown"},unknown_completion_model="Each U is independently allowed O, M or I; known cells fixed, unselected waves not counted; not an assertion of actual state.",horizons=horizons)
    if len(canon(result).encode("ascii"))>MAX_OUTPUT:fail()
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=old._unique,parse_int=old._number,parse_float=old._number,parse_constant=old._number)
        result=audit(req)
    except (ValueError,TypeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
