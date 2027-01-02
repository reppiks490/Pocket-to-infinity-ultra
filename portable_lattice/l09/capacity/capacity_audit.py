"""L09-B fixed weighted half-open demand/capacity receipt audit."""
import collections
import hashlib
import json
import sys

from portable_lattice.l09 import interval_ledger as l09

MAX_OUTPUT=16*1024*1024
MAX_WEIGHT=(1<<31)-1


def _nonnegative(v):
    if type(v) is not int or not 0<=v<=MAX_WEIGHT:raise ValueError('Invalid bounded nonnegative integer.')
    return v

def _canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')


def audit(window,intervals,capacity):
    """Compute exact weighted load via all clipped intervals, not capped witnesses."""
    cap=_nonnegative(capacity)
    if type(intervals) is not list or len(intervals)>l09.MAX_INTERVALS:raise ValueError('Invalid interval array.')
    weights={};base=[]
    for row in intervals:
        if type(row) is not dict or row.keys()!={'id','start','end','weight'}:raise ValueError('Invalid weighted interval.')
        id=l09._id(row['id'])
        if id in weights:raise ValueError('Duplicate interval ID.')
        weights[id]=_nonnegative(row['weight'])
        base.append({k:row[k] for k in ('id','start','end')})
    ledger=l09.analyze(window,base)
    lo,hi=ledger['window']
    changes=collections.defaultdict(lambda:[0,0,0])
    changes[lo];changes[hi]
    accounting=[];raw=inside=outside=0
    for entry in ledger['intervals']:
        id=entry['id'];weight=weights[id]
        a=entry['input_duration']*weight;b=entry['inside_duration']*weight;c=entry['outside_duration']*weight
        raw+=a;inside+=b;outside+=c
        accounting.append(dict(**entry,weight=weight,raw_demand_unit_time=str(a),
                               inside_demand_unit_time=str(b),outside_demand_unit_time=str(c)))
        if entry['inside'] is not None:
            start,end=entry['inside']
            for t,sign in ((start,1),(end,-1)):
                d=changes[t];d[0]+=sign*weight;d[1]+=sign;d[2]+=sign*(weight==0)
    load=active=zeros=0;points=sorted(changes);segments=[]
    durations=dict(window=hi-lo,over=0,at=0,under=0,idle=0,empty=0,zero_weight_only=0)
    swept=overload=unused=0; peak=0
    for i,t in enumerate(points):
        d=changes[t];load+=d[0];active+=d[1];zeros+=d[2]
        if min(load,active,zeros)<0 or zeros>active:raise RuntimeError('Invalid sweep state.')
        if i+1==len(points):break
        end=points[i+1];dt=end-t
        status='over' if load>cap else 'at' if load==cap else 'under'
        deficit=max(0,load-cap);spare=max(0,cap-load)
        durations[status]+=dt
        if load==0:durations['idle']+=dt
        if active==0:durations['empty']+=dt
        elif load==0:durations['zero_weight_only']+=dt
        swept+=load*dt;overload+=deficit*dt;unused+=spare*dt;peak=max(peak,load)
        original=ledger['segments'][i]
        if (original['start'],original['end'],original['count'])!=(t,end,active):
            raise RuntimeError('Weighted and unweighted segment boundary mismatch.')
        segments.append(dict(start=t,end=end,load=load,active_count=active,zero_weight_count=zeros,
                             status=status,idle=load==0,overload_units=deficit,unused_capacity_units=spare,
                             demand_unit_time=str(load*dt),overload_unit_time=str(deficit*dt),
                             unused_capacity_unit_time=str(spare*dt)))
    budget=cap*(hi-lo)
    checks=dict(window_partition=durations['over']+durations['at']+durations['under']==hi-lo,
                idle_partition=durations['empty']+durations['zero_weight_only']==durations['idle'],
                raw_partition=raw==inside+outside, weighted_sweep=swept==inside and load==active==zeros==0,
                capacity_balance=inside+unused==budget+overload,
                segment_alignment=len(segments)==len(ledger['segments']))
    if not all(checks.values()):raise RuntimeError('Weighted conservation mismatch.')
    return dict(schema='pocket.lattice.l09.capacity_audit.v1',scope='supplied_declared_weights_and_capacity_only',
                capacity=cap,window=[lo,hi],peak_load=peak,durations=durations,
                unit_time=dict(demand_raw=str(raw),demand_inside=str(inside),demand_outside=str(outside),
                               capacity=str(budget),overload=str(overload),unused_capacity=str(unused)),
                segments=segments,interval_accounting=accounting,unweighted_ledger=ledger,
                conservation=checks,
                request_canonical_sha256=hashlib.sha256(_canonical(dict(window=[lo,hi],capacity=cap,
                  intervals=sorted(intervals,key=lambda r:r['id'])))).hexdigest())


def main():
    try:
        raw=sys.stdin.buffer.read(l09.MAX_BYTES+1)
        if len(raw)>l09.MAX_BYTES:raise ValueError('Oversize request.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=l09._object,parse_int=l09._integer,
                       parse_float=l09._reject,parse_constant=l09._reject)
        if type(req) is not dict or req.keys()!={'window','intervals','capacity'}:raise ValueError('Invalid request.')
        result=audit(**req);result['request_sha256']=hashlib.sha256(raw).hexdigest()
        data=_canonical(result)
        if len(data)>MAX_OUTPUT:raise ValueError('Oversize report.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L09 weighted capacity request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data+b'\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
