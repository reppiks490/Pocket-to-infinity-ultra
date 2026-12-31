"""Exact adjacent independent supplied-row survey bound differences."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

# Fixed standalone import root, not caller-controlled dispatch.
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from portable_lattice.l10.bounds import eligibility_bounds
from portable_lattice.l10 import survey_flow

MAX_ROSTER=5000
MAX_WAVES=32
MAX_TOTAL_RECORDS=10000
MAX_ROSTER_WAVE_ENTRIES=100000
MAX_OUTPUT=16*1024*1024


def _schema(v,keys):
    if type(v) is not dict or v.keys()!=keys:raise ValueError('Invalid envelope.')
def _stable(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def _sha(v):return hashlib.sha256(_stable(v)).hexdigest()
def _fraction(v):return Fraction(v['numerator'],v['denominator'])
def _emit(v):return dict(numerator=v.numerator,denominator=v.denominator)


def _difference(a,b):
    possible=a['valid_assignment_available'] and b['valid_assignment_available']
    undef=a['undefined_assignment_possible'] or b['undefined_assignment_possible']
    result=dict(defined_pair_available=possible,undefined_assignment_possible=undef,
                before_undefined_assignment_possible=a['undefined_assignment_possible'],
                after_undefined_assignment_possible=b['undefined_assignment_possible'],
                conditional_on_both_positive_denominators=True,
                classification='unavailable',minimum_delta=None,maximum_delta=None,
                minimum_witness=None,maximum_witness=None)
    if possible:
        lo=_fraction(b['minimum']['fraction'])-_fraction(a['maximum']['fraction'])
        hi=_fraction(b['maximum']['fraction'])-_fraction(a['minimum']['fraction'])
        if lo>hi:raise RuntimeError('Difference bounds invariant failed.')
        kind='guaranteed_greater' if lo>0 else 'guaranteed_less' if hi<0 else 'exact_equal' if lo==hi==0 else 'overlap_or_touch'
        result.update(classification=kind,minimum_delta=_emit(lo),maximum_delta=_emit(hi),
                      minimum_witness=dict(before_endpoint='maximum',after_endpoint='minimum',
                                           before=a['maximum'],after=b['minimum']),
                      maximum_witness=dict(before_endpoint='minimum',after_endpoint='maximum',
                                           before=a['minimum'],after=b['maximum']))
    return result


def audit(roster_ids,waves):
    """No missing roster imputation, no cross-wave eligibility coupling."""
    if type(roster_ids) is not list or len(roster_ids)>MAX_ROSTER:raise ValueError('Invalid roster.')
    roster={survey_flow._id(x) for x in roster_ids}
    if len(roster)!=len(roster_ids):raise ValueError('Duplicate roster ID.')
    if (type(waves) is not list or not 1<=len(waves)<=MAX_WAVES
        or len(waves)*len(roster)>MAX_ROSTER_WAVE_ENTRIES):raise ValueError('Invalid waves.')
    out=[];seen=set();total=0
    for w in waves:
        _schema(w,{'wave_id','records'})
        id=survey_flow._id(w['wave_id'])
        if id in seen:raise ValueError('Duplicate wave ID.')
        seen.add(id)
        rows=w['records']
        if type(rows) is not list or len(rows)>eligibility_bounds.MAX_RECORDS:raise ValueError('Invalid records.')
        total+=len(rows)
        if total>MAX_TOTAL_RECORDS:raise ValueError('Too many total wave records.')
        bounds=eligibility_bounds.bounds(rows)
        reported={r['id'] for r in rows}
        if not reported<=roster:raise ValueError('Record absent from roster.')
        missing=sorted(roster-reported)
        out.append(dict(wave_id=id,reported_roster_count=len(reported),unreported_roster_count=len(missing),
                        unreported_roster_ids=missing,roster_fully_reported=not missing,
                        scope='supplied_wave_records_only; unreported roster members not imputed',
                        bounds=bounds,receipt=dict(records_sha256=_sha(sorted(rows,key=lambda r:r['id'])),
                                                  bounds_sha256=_sha(bounds))))
    adjacent=[]
    for a,b in zip(out,out[1:]):
        adjacent.append(dict(before_wave_id=a['wave_id'],after_wave_id=b['wave_id'],
                             both_roster_fully_reported=a['roster_fully_reported'] and b['roster_fully_reported'],
                             scope='each supplied wave independently; no joint longitudinal inference',
                             metrics={k:_difference(a['bounds']['metrics'][k],b['bounds']['metrics'][k])
                                      for k in eligibility_bounds.METRICS}))
    return dict(schema='pocket.lattice.e10.wave_bounds_difference.v1',
                scope='supplied synthetic wave records only; no unreported roster eligibility, invitation or response imputed',
                assignments_independent_across_waves_by_assumption=True,
                conditional_on_positive_denominators=True,population_rate_estimated=False,
                causal_trend_verified=False,joint_longitudinal_rate_inferred=False,source_completeness_verified=False,
                roster_count=len(roster),roster_sha256=_sha(sorted(roster)),wave_count=len(out),
                waves=out,adjacent_differences=adjacent)


def _object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON property.')
        out[k]=v
    return out

def _number(_):raise ValueError('Unexpected numeric input.')


def main():
    try:
        raw=sys.stdin.buffer.read(eligibility_bounds.MAX_BYTES+1)
        if len(raw)>eligibility_bounds.MAX_BYTES:raise ValueError('Oversize input.')
        q=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_number,
                     parse_float=_number,parse_constant=_number)
        _schema(q,{'roster_ids','waves'})
        result=audit(**q);result['request_sha256']=hashlib.sha256(raw).hexdigest()
        encoded=_stable(result)
        if len(encoded)>MAX_OUTPUT:raise ValueError('Oversize output.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded ordered wave bounds request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(encoded+b'\n');return 0

if __name__=='__main__':raise SystemExit(main())
