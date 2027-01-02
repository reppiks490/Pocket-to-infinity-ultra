"""Fixed offline variable declared capacity accounting."""
import hashlib
import json
import sys
from collections import defaultdict
from portable_lattice.l09 import interval_ledger as base
from portable_lattice.l09.capacity import capacity_audit as fixed

def audit(window, intervals, schedule):
    prior=fixed.audit(window,intervals,0)
    lo,hi=prior['window']
    if type(schedule) is not list or len(schedule)>base.MAX_INTERVALS:
        raise ValueError('invalid schedule')
    spans=[]
    for row in schedule:
        if type(row) is not dict or row.keys()!={'start','end','capacity'}:
            raise ValueError('invalid capacity span')
        a,b=base._endpoint(row['start']),base._endpoint(row['end'])
        c=fixed._nonnegative(row['capacity'])
        if not lo<=a<b<=hi:raise ValueError('span outside or not positive')
        spans.append((a,b,c))
    spans.sort()
    if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):raise ValueError('overlapping capacity spans')
    changes=defaultdict(lambda:[0,0,0])
    changes[lo];changes[hi]
    for row in prior['interval_accounting']:
        if row['inside'] is not None:
            a,b=row['inside'];w=row['weight']
            for t,s in ((a,1),(b,-1)):
                d=changes[t];d[0]+=s*w;d[1]+=s;d[2]+=s*(w==0)
    for a,b,c in spans:changes[a];changes[b]
    points=sorted(changes);segments=[]
    dur=dict(window=hi-lo,known=0,unknown=0,over=0,at=0,under=0,idle=0,empty=0,zero_weight_only=0)
    u=dict(known_demand=0,unknown_demand=0,capacity=0,overload=0,unused=0)
    load=active=zeros=peak=0;j=0
    for i,t in enumerate(points):
        dx=changes[t];load+=dx[0];active+=dx[1];zeros+=dx[2]
        if min(load,active,zeros)<0 or zeros>active:raise RuntimeError('invalid sweep state')
        if i+1==len(points):break
        end=points[i+1];dt=end-t
        while j<len(spans) and spans[j][1]<=t:j+=1
        c=spans[j][2] if j<len(spans) and spans[j][0]<=t<spans[j][1] else None
        if c is None:
            status='unknown';overload=unused=None;u['unknown_demand']+=load*dt
        else:
            status='over' if load>c else 'at' if load==c else 'under'
            overload=max(0,load-c);unused=max(0,c-load)
            dur['known']+=dt
            u['known_demand']+=load*dt;u['capacity']+=c*dt;u['overload']+=overload*dt;u['unused']+=unused*dt
        dur[status]+=dt;dur['idle']+=dt*(load==0);dur['empty']+=dt*(active==0)
        dur['zero_weight_only']+=dt*(load==0 and active>0);peak=max(peak,load)
        segments.append(dict(start=t,end=end,capacity=c,status=status,load=load,
            active_count=active,zero_weight_count=zeros,idle=load==0,
            demand_unit_time=str(load*dt),capacity_unit_time=None if c is None else str(c*dt),
            overload_unit_time=None if overload is None else str(overload*dt),
            unused_capacity_unit_time=None if unused is None else str(unused*dt)))
    u.update({k:int(prior['unit_time'][k]) for k in ('demand_raw','demand_inside','demand_outside')})
    checks=dict(window_partition=dur['known']+dur['unknown']==hi-lo,
        known_status_partition=dur['over']+dur['at']+dur['under']==dur['known'],
        known_schedule_duration=dur['known']==sum(b-a for a,b,c in spans),
        known_capacity_budget=u['capacity']==sum((b-a)*c for a,b,c in spans),
        known_capacity_balance=u['known_demand']+u['unused']==u['capacity']+u['overload'],
        raw_partition=u['demand_raw']==u['demand_inside']+u['demand_outside'],
        demand_partition=u['known_demand']+u['unknown_demand']==u['demand_inside'],
        idle_partition=dur['idle']==dur['empty']+dur['zero_weight_only'],
        terminal_zero=load==active==zeros==0)
    if not all(checks.values()):raise RuntimeError('internal conservation mismatch')
    return dict(schema='pocket.lattice.l09.variable_capacity.v1',
        scope='supplied_declared_demands_and_capacity_spans_only',
        window=[lo,hi],peak_load=peak,durations=dur,
        unit_time={k:str(v) for k,v in u.items()},segments=segments,
        interval_accounting=prior['interval_accounting'],conservation=checks,
        request_canonical_sha256=hashlib.sha256(fixed._canonical(dict(window=[lo,hi],
            intervals=sorted(intervals,key=lambda r:r['id']),schedule=[dict(start=a,end=b,capacity=c) for a,b,c in spans]))).hexdigest())
def main():
    try:
        raw=sys.stdin.buffer.read(base.MAX_BYTES+1)
        if len(raw)>base.MAX_BYTES:raise ValueError('oversize')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=base._object,parse_int=base._integer,
            parse_float=base._reject,parse_constant=base._reject)
        if type(req) is not dict or req.keys()!={'window','intervals','schedule'}:raise ValueError('invalid request')
        result=audit(**req);result['request_sha256']=hashlib.sha256(raw).hexdigest()
        data=fixed._canonical(result)
        if len(data)>fixed.MAX_OUTPUT:raise ValueError('oversize report')
    except (ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected valid variable capacity request."}}',file=sys.stderr);return 2
    sys.stdout.buffer.write(data+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
