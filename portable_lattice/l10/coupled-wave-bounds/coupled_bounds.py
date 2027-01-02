"""L10 V3-A: bounded exact conditional arithmetic with explicit eligibility coupling."""
from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
import sys

# Fixed package root, not caller-controlled dispatch.
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from portable_lattice.l10 import survey_flow
from portable_lattice.l10.bounds import eligibility_bounds

MAX_BYTES=1_048_576
MAX_RECORDS=5_000
MAX_VARIABLES=12
MAX_OUTPUT=1_048_576
METRICS=eligibility_bounds.METRICS

def _require(c):
    if not c: raise ValueError("invalid coupled-wave request")

def _stable(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _fraction(v):
    return None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
def _from_fraction(v):
    return Fraction(v["numerator"],v["denominator"])
def _object(pairs):
    out={}
    for k,v in pairs:
        _require(k not in out);out[k]=v
    return out
def _number(_):
    raise ValueError("numeric input disallowed")

def audit(spec):
    """Exactly two waves; only supplied unknown rows may share one assignment."""
    _require(type(spec) is dict and spec.keys()=={"roster_ids","waves","shared_unknown_ids"})
    roster=spec["roster_ids"];waves=spec["waves"];shared=spec["shared_unknown_ids"]
    _require(type(roster) is list and len(roster)<=MAX_RECORDS)
    roster_set={survey_flow._id(x) for x in roster}
    _require(len(roster)==len(roster_set))
    _require(type(waves) is list and len(waves)==2)
    _require(type(shared) is list and len(shared)<=MAX_VARIABLES)
    shared_set={survey_flow._id(x) for x in shared}
    _require(len(shared)==len(shared_set))
    rows=[];unknown=[];independent=[];wave_ids=[]
    for wave in waves:
        _require(type(wave) is dict and wave.keys()=={"wave_id","records"})
        wave_ids.append(survey_flow._id(wave["wave_id"]))
        table=wave["records"]
        # Reviewed exact original validation plus independent sharp single-wave endpoints.
        independent.append(eligibility_bounds.bounds(table))
        index={r["id"]:r for r in table}
        _require(set(index)<=roster_set)
        rows.append(index)
        unknown.append({r["id"] for r in table if r["eligibility"]=="unknown"})
    _require(wave_ids[0]!=wave_ids[1])
    _require(shared_set <= unknown[0]&unknown[1])
    # Lexical deterministic bit order; only explicitly declared unknown repeated IDs coupled.
    variables=[(None,x) for x in sorted(shared_set)]
    variables += [(w,x) for w in range(2) for x in sorted(unknown[w]-shared_set)]
    _require(len(variables)<=MAX_VARIABLES)
    assignment_count=1<<len(variables)
    metrics={}
    for name,(invited_only,statuses) in METRICS.items():
        def contribution(r):
            d=int(not invited_only or r["invited"])
            n=int(r["invited"] and r["response_status"] in statuses)
            if not 0<=n<=d:raise RuntimeError("survey count invariant")
            return n,d
        bases=[]
        for table in rows:
            pairs=[contribution(r) for r in table.values() if r["eligibility"]=="eligible"]
            bases.append((sum(n for n,d in pairs),sum(d for n,d in pairs)))
        effects=[]
        for w,x in variables:
            effects.append(tuple(contribution(rows[i][x]) if w in (None,i) else (0,0) for i in range(2)))
        lo=hi=None;lo_w=hi_w=None
        defined=before_undef=after_undef=both_undef=0
        for bits in product((False,True),repeat=len(variables)):
            n,d=bases[0];nn,dd=bases[1]
            for take,effect in zip(bits,effects):
                if take:
                    n+=effect[0][0];d+=effect[0][1];nn+=effect[1][0];dd+=effect[1][1]
            if not(0<=n<=d and 0<=nn<=dd):raise RuntimeError("count invariant")
            before_undef+=not d;after_undef+=not dd;both_undef+=not d and not dd
            if not d or not dd:continue
            defined+=1
            delta=Fraction(nn,dd)-Fraction(n,d)
            if lo is None or delta<lo or delta>hi:
                maps=[{},{}]
                for (w,x),v in zip(variables,bits):
                    for i in range(2):
                        if w in (None,i):maps[i][x]=v
                witness=dict(unknown_assignments=maps,before=dict(numerator=n,denominator=d),after=dict(numerator=nn,denominator=dd))
                if lo is None or delta<lo:lo,lo_w=delta,witness
                if hi is None or delta>hi:hi,hi_w=delta,witness
        if defined+before_undef+after_undef-both_undef!=assignment_count:
            raise RuntimeError("assignment conservation failed")
        a,b=[r["metrics"][name] for r in independent]
        ind_lo=ind_hi=None
        if a["valid_assignment_available"] and b["valid_assignment_available"]:
            ind_lo=_from_fraction(b["minimum"]["fraction"])-_from_fraction(a["maximum"]["fraction"])
            ind_hi=_from_fraction(b["maximum"]["fraction"])-_from_fraction(a["minimum"]["fraction"])
        if defined and not (ind_lo is not None and ind_lo<=lo<=hi<=ind_hi):
            raise RuntimeError("joint interval not contained in independent envelope")
        tighter=bool(defined and (lo>ind_lo or hi<ind_hi))
        classification="unavailable" if not defined else "guaranteed_greater" if lo>0 else "guaranteed_less" if hi<0 else "exact_equal" if lo==hi==0 else "overlap_or_touch"
        metrics[name]=dict(defined_assignment_count=defined,
                           undefined_assignment_count=assignment_count-defined,
                           before_undefined_assignment_count=before_undef,
                           after_undefined_assignment_count=after_undef,
                           both_undefined_assignment_count=both_undef,
                           minimum_delta=_fraction(lo),maximum_delta=_fraction(hi),
                           minimum_witness=lo_w,maximum_witness=hi_w,
                           classification=classification,
                           conditional_on_both_positive_denominators=True,
                           strictly_tighter=tighter,
                           joint_defined_unavailable_despite_independent=not defined and ind_lo is not None,
                           independent_envelope=dict(minimum_delta=_fraction(ind_lo),maximum_delta=_fraction(ind_hi)))
    normalized=dict(roster_ids=sorted(roster_set),shared_unknown_ids=sorted(shared_set),
                    waves=[dict(wave_id=w,records=sorted(table.values(),key=lambda r:r["id"])) for w,table in zip(wave_ids,rows)])
    return dict(schema="pocket.lattice.l10.coupled_wave_bounds.v1",
                scope="supplied synthetic records only; no unreported roster rows imputed",
                explicit_shared_unknown_eligibility_only=True,
                all_other_unknown_assignments_independent_by_assumption=True,
                invitation_and_recorded_response_fixed=True,
                population_rate_estimated=False,causal_trend_verified=False,
                individual_change_inferred=False,source_completeness_verified=False,
                roster_count=len(roster_set),wave_ids=wave_ids,
                reported_roster_counts=[len(x) for x in rows],
                unreported_roster_counts=[len(roster_set)-len(x) for x in rows],
                shared_unknown_count=len(shared_set),unknown_variable_count=len(variables),
                assignment_count=assignment_count,metrics=metrics,
                canonical_request_sha256=hashlib.sha256(_stable(normalized)).hexdigest())

def run(raw):
    _require(type(raw) is bytes and len(raw)<=MAX_BYTES)
    return audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                      parse_int=_number,parse_float=_number,parse_constant=_number))
def main():
    try:
        out=_stable(run(sys.stdin.buffer.read(MAX_BYTES+1)))
        _require(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded synthetic coupled-wave request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(out+b"\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
