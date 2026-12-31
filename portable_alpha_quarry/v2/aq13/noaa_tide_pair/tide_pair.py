# AQ13 V2 NOAA CO-OPS synthetic tide pair
"""Offline exact paired residual audit; never retrieves or predicts tide levels."""
import collections
import datetime as dt
import fractions as F
import hashlib
import json
import re
import sys
CONTEXT={'station','datum','units','time_zone','window_start','window_end','product'}
DATUMS={'CRD','IGLD','LWD','MHHW','MHW','MTL','MSL','MLW','MLLW','NAVD','STND'}
DATE=re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}\Z')
DEC=re.compile(r'[+-]?(?:[0-9]{1,9}(?:\.[0-9]{1,9})?|\.[0-9]{1,9})\Z')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def timestamp(v):
    require(isinstance(v,str) and DATE.fullmatch(v),'invalid_time')
    try:return dt.datetime.strptime(v,'%Y-%m-%d %H:%M')
    except ValueError:raise ValueError('invalid_time') from None
def rational(v,reason):
    require(isinstance(v,str) and DEC.fullmatch(v),reason)
    return F.Fraction(v)
def q(x):return str(x.numerator)+'/'+str(x.denominator)
def utc(t):return t.isoformat(timespec='minutes')+'Z'
def validate(section,product,field):
    require(isinstance(section,dict) and set(section)=={'context','response'},'section_shape')
    c=section['context'];r=section['response']
    require(isinstance(c,dict) and set(c)==CONTEXT,'context_shape')
    require(c['product']==product and c['time_zone']=='gmt','unsupported_product_or_time_zone')
    require(isinstance(c['station'],str) and re.fullmatch(r'[0-9]{7}',c['station']),'invalid_station')
    require(isinstance(c['datum'],str) and c['datum'] in DATUMS,'invalid_datum')
    require(c['units'] in ('metric','english'),'unsupported_units')
    a=timestamp(c['window_start']);b=timestamp(c['window_end'])
    require(a.minute%6==0 and b.minute%6==0 and 0<(b-a).total_seconds()<=86400,'window_grid_or_limit')
    require(isinstance(r,dict) and set(r) in ({field},{field,'metadata'}),'response_shape')
    metadata='metadata' in r
    if metadata:
        require(isinstance(r['metadata'],dict) and r['metadata'].get('id')==c['station'],'station_metadata_mismatch')
    require(isinstance(r[field],list) and len(r[field])<=240,'row_limit')
    return c,a,b,r[field],metadata
def scan(rows,a,b,observed):
    # Count every parseable in-window grid timestamp before quality filtering,
    # so a duplicate cannot be silently resolved by preferring a valid row.
    times=[];counts=collections.Counter()
    for row in rows:
        try:
            require(isinstance(row,dict),'row_shape')
            t=timestamp(row.get('t'))
            require(a<=t<b and t.minute%6==0,'outside_or_off_grid')
            times.append((t,None));counts[t]+=1
        except ValueError as e:times.append((None,str(e)))
    accepted={};rejects=collections.Counter()
    for row,(t,error) in zip(rows,times):
        try:
            if error:raise ValueError(error)
            require(counts[t]==1,'duplicate_time')
            require(set(row)==({'t','v','s','f','q'} if observed else {'t','v'}),'row_shape')
            if observed:
                require(row['q']=='v','not_verified')
                flags=row['f']
                require(isinstance(flags,str) and re.fullmatch(r'[01],[01],[01],[01]',flags),'invalid_flags')
                require(flags=='0,0,0,0','verified_flags_set')
                require(rational(row['s'],'invalid_sigma')>=0,'invalid_sigma')
            accepted[t]=rational(row['v'],'invalid_value')
        except ValueError as e:rejects[str(e)]+=1
    return accepted,{'input_rows':len(rows),'accepted_rows':len(accepted),'rejected_rows':sum(rejects.values()),'reason_counts':dict(rejects)}
def calculate(p,raw):
    require(isinstance(p,dict) and set(p)=={'observed','predicted'},'input_shape')
    co,a,b,orows,om=validate(p['observed'],'water_level','data')
    cp,ap,bp,prows,pm=validate(p['predicted'],'predictions','predictions')
    require(all(co[k]==cp[k] for k in CONTEXT-{'product'}),'context_mismatch')
    o,oa=scan(orows,a,b,True);v,pa=scan(prows,ap,bp,False)
    paired=sorted(o.keys()&v.keys())
    residuals=[o[t]-v[t] for t in paired]
    match=[{'time_utc':utc(t),'observed_exact':q(o[t]),'predicted_exact':q(v[t]),'residual_exact':q(e)} for t,e in zip(paired,residuals)]
    return {'schema':'aq13.noaa-synthetic-pair.v1','provenance':'caller_supplied_context_not_authenticated',
            'input_sha256':hashlib.sha256(raw).hexdigest(),'station':co['station'],'datum':co['datum'],
            'unit':'m' if co['units']=='metric' else 'ft','time_zone':'GMT','window_start_utc':utc(a),'window_end_exclusive_utc':utc(b),
            'observed_metadata_id_present':om,'predicted_metadata_id_present':pm,
            'observed_accounting':oa,'predicted_accounting':pa,'matched_count':len(match),
            'observed_only_count':len(o.keys()-v.keys()),'predicted_only_count':len(v.keys()-o.keys()),
            'bias_exact':q(sum(residuals)/len(match)) if match else None,
            'mae_exact':q(sum(map(abs,residuals))/len(match)) if match else None,
            'pairs':match,'scope':'Synthetic offline contract; matched accepted sample residuals only. Not actual NOAA observations, tide predictions, operational decisions, navigation, or time-weighted coverage.'}
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate_json_key');d[k]=v
    return d
def bad(_):raise ValueError('nonfinite_json')
def main():
    try:
        raw=sys.stdin.buffer.read(65537)
        require(len(raw)<=65536,'input_limit')
        p=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad)
        print(json.dumps(calculate(p,raw),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,ArithmeticError) as e:
        print(json.dumps({'error':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
