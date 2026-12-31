# AQ13 V2 synthetic discharge volume
"""Offline explicit linear-segment educational volume estimate; no data retrieval."""
import collections
import datetime as dt
import fractions as F
import hashlib
import json
import re
import sys

TIME=re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:0[0-9]|1[0-4]):[0-5][0-9])\Z')
NUM=re.compile(r'[+-]?(?:[0-9]{1,18}(?:\.[0-9]{1,12})?|\.[0-9]{1,12})\Z')
TOKEN=re.compile(r'[A-Za-z0-9_-]{1,80}\Z')
UNITS={'ft3/s':'ft3','m3/s':'m3'}
def require(ok,code):
    if not ok:raise ValueError(code)
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate_json_key');d[k]=v
    return d
def bad(_):raise ValueError('nonfinite_json')
def timestamp(s):
    require(isinstance(s,str) and TIME.fullmatch(s),'invalid_time')
    if s[-6:-3] in ('+14','-14'):require(s[-2:]=='00','invalid_time')
    try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone.utc)
    except (ValueError,OverflowError):raise ValueError('invalid_time') from None
def q(x):
    x=F.Fraction(x);return f'{x.numerator}/{x.denominator}'
def sec(delta):
    return F.Fraction((delta.days*86400+delta.seconds)*1000000+delta.microseconds,1000000)
def at(t):return t.isoformat(timespec='microseconds').replace('+00:00','Z')
def calculate(p,raw):
    require(isinstance(p,dict) and set(p)=={'model','max_gap_seconds','collection'},'input_shape')
    require(p['model']=='linear_between_adjacent_accepted_samples','explicit_model_required')
    gap=p['max_gap_seconds'];require(type(gap)==int and 1<=gap<=86400,'gap_limit')
    c=p['collection'];require(isinstance(c,dict) and c.get('type')=='FeatureCollection' and isinstance(c.get('features'),list),'collection_shape')
    features=c['features'];require(1<=len(features)<=1000,'row_limit')
    signature=None;groups=collections.defaultdict(list)
    for f in features:
        require(isinstance(f,dict) and f.get('type')=='Feature' and isinstance(f.get('properties'),dict),'feature_shape')
        v=f['properties']
        sid=v.get('time_series_id');site=v.get('monitoring_location_id');param=v.get('parameter_code');stat=v.get('statistic_id');unit=v.get('unit_of_measure')
        require(isinstance(sid,str) and TOKEN.fullmatch(sid) and isinstance(site,str) and TOKEN.fullmatch(site),'identity_required')
        require(param=='00060' and stat=='00000' and isinstance(unit,str) and unit in UNITS,'unsupported_discharge_scope')
        sig=(sid,site,param,stat,unit)
        if signature is None:signature=sig
        require(signature==sig,'mixed_series_or_units')
        t=timestamp(v.get('time'));groups[t].append(v)
    times=sorted(groups);status={};reasons=collections.Counter();accepted={}
    require(sec(times[-1]-times[0])<=31*86400,'time_span_limit')
    for t in times:
        rows=groups[t]
        if len(rows)>1:
            status[t]='duplicate_timestamp';reasons['duplicate_timestamp']+=len(rows);continue
        v=rows[0];val=v.get('value')
        if v.get('approval_status')!='Approved':code='not_approved'
        elif 'qualifier' not in v or v['qualifier'] not in (None,''):code='qualified_or_unknown'
        elif val is None or val=='':code='missing_value'
        elif not isinstance(val,str) or not NUM.fullmatch(val):code='invalid_value'
        elif F.Fraction(val)<0:code='negative_discharge'
        else:
            code='accepted';accepted[t]=F.Fraction(val)
        status[t]=code;reasons[code]+=1
    intervals=[];counts=collections.Counter();volume=F.Fraction();duration=F.Fraction()
    for a,b in zip(times,times[1:]):
        elapsed=sec(b-a);v=None
        if a not in accepted or b not in accepted:code='rejected_endpoint'
        elif elapsed>gap:code='gap_exceeds_limit'
        else:
            code='included';v=(accepted[a]+accepted[b])*elapsed/2
            volume+=v;duration+=elapsed
        counts[code]+=1
        intervals.append({'start_utc':at(a),'end_utc':at(b),'duration_seconds_exact':q(elapsed),
                          'status':code,'volume_exact':q(v) if v is not None else None,
                          'endpoint_status':[status[a],status[b]]})
    span=sec(times[-1]-times[0])
    require(sum(reasons.values())==len(features) and duration<=span,'internal_accounting')
    return {'schema':'aq13.discharge-volume.v1','input_sha256':hashlib.sha256(raw).hexdigest(),'rate_unit':signature[-1],
            'volume_unit':UNITS[signature[-1]],'row_reason_counts':dict(reasons),'interval_reason_counts':dict(counts),
            'observed_span_seconds_exact':q(span),'included_seconds_exact':q(duration),'omitted_seconds_exact':q(span-duration),
            'included_volume_exact':q(volume) if counts['included'] else None,'intervals':intervals,
            'scope':'Fabricated educational input; explicitly assumed linear adjacent approved nonnegative discharge segments only. No extrapolation, no whole-period total, no verified physical measurement or operational use.'}
def main():
    try:
        raw=sys.stdin.buffer.read(262145);require(len(raw)<=262144,'input_limit')
        p=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad)
        print(json.dumps(calculate(p,raw),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,OverflowError,ArithmeticError) as e:
        print(json.dumps({'error':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
