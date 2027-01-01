"""Exact unique UTC-grid timestamp membership vs a declared capacity envelope."""
import collections
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys
import types
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l09/capacity-envelope/envelope.py', 9560, '787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89'),
('portable_lattice/l09/interval_ledger.py', 6380, '8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'),
('portable_lattice/l03/grid_coverage.py', 5739, 'eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868'),
)
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact grid envelope alignment."}}\n'
MAX_WIRE=524288
MAX_OUTPUT=524288
CLASSES=('unique_on_grid','duplicate_on_grid','missing_on_grid')
STATES=('guaranteed_overload','possible_only_overload','no_overload_possible','unknown')
METRICS=('capacity','deficit','unused')
def check(v):
    if not v:raise ValueError('invalid grid envelope alignment')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def is_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def load():
    held=[]
    for rel,size,pin in PINS:
        p=ROOT/rel;check(not p.is_symlink())
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin);held.append((p,b))
    # All three literal exact reviewed files preflight before activation;
    # A independently rechecks/compiles its fixed root from exact bytes.
    out=[]
    for index,name in ((0,'_l09h_reviewed_envelope'),(2,'_l09h_reviewed_grid')):
        p,b=held[index];m=types.ModuleType(name);m.__file__=str(p)
        exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);out.append(m)
    return out
try:A,G=load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def timestamp(v):
    # Independent Gregorian UTC second conversion, no POSIX float/timezone inference.
    check(type(v) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',v) is not None)
    return dt.datetime(int(v[:4]),int(v[5:7]),int(v[8:10]),int(v[11:13]),int(v[14:16]),int(v[17:19]),tzinfo=dt.timezone.utc)
def seconds(delta):return delta.days*86400+delta.seconds
def fmt(t):return t.isoformat(timespec='seconds').removesuffix('+00:00')+'Z'
def grid_model(q,actual):
    begin,end=timestamp(q['start']),timestamp(q['end']);length=seconds(end-begin);step=q['step_seconds']
    check(0<=length<=2**31-1 and type(step) is int and step>0)
    expected=(length+step-1)//step;check(expected<=128)
    obs=collections.Counter();off=collections.Counter();outside=collections.Counter()
    for s in q['observations']:
        offset=seconds(timestamp(s)-begin)
        if offset<0 or offset>=length:outside[s,'before_start' if offset<0 else 'at_or_after_end']+=1
        elif offset%step:off[s]+=1
        else:obs[offset//step]+=1
    def boundary(i):return fmt(begin+dt.timedelta(seconds=min(length,i*step)))
    bounds=[];gaps=[];counts=collections.Counter()
    for i in range(expected):
        m=obs[i];c=CLASSES[0 if m==1 else 1 if m>1 else 2];counts[c]+=1
        bounds.append((i*step,min(length,(i+1)*step),c))
        if not m:
            if gaps and gaps[-1]['end']==boundary(i):
                gaps[-1]['end']=boundary(i+1);gaps[-1]['buckets']+=1
            else:gaps.append(dict(start=boundary(i),end=boundary(i+1),buckets=1))
    observed=sum(bool(obs[i]) for i in range(expected));excess=sum(obs.values())-observed
    check(actual['observation_only'] is True)
    check(actual['expected_buckets']==expected and actual['observed_buckets']==observed and actual['missing_buckets']==expected-observed)
    check(actual['duplicate_on_grid_observations']==excess and actual['off_grid_observations']==sum(off.values()) and actual['out_of_window_observations']==sum(outside.values()))
    check(actual['total_observations']==len(q['observations'])==observed+excess+sum(off.values())+sum(outside.values()))
    check(actual['observed_points']==[dict(timestamp=boundary(i),count=obs[i]) for i in sorted(obs) if obs[i]])
    check(actual['off_grid_points']==[dict(timestamp=s,count=n) for s,n in sorted(off.items())])
    check(actual['out_of_window_points']==[dict(timestamp=s,count=n,side=side) for (s,side),n in sorted(outside.items())] and actual['gap_ranges']==gaps)
    return length,bounds,{c:counts[c] for c in CLASSES}
def empty_counts():
    return dict(known=0,unknown=0,known_demand=0,unknown_demand=0,capacity=[0,0],deficit=[0,0],unused=[0,0])
def accum(t,n,d,cap):
    if cap is None:t['unknown']+=n;t['unknown_demand']+=d*n
    else:
        l,u=cap;t['known']+=n;t['known_demand']+=d*n
        for k,(a,b) in [('capacity',(l,u)),('deficit',(max(0,d-u),max(0,d-l))),('unused',(max(0,l-d),max(0,u-d)))]:
            t[k][0]+=a*n;t[k][1]+=b*n
def summary(t):
    if t['known']:
        check(t['known_demand']+t['unused'][0]==t['capacity'][0]+t['deficit'][1])
        check(t['known_demand']+t['unused'][1]==t['capacity'][1]+t['deficit'][0])
    return dict(duration_seconds=t['known']+t['unknown'],known_duration_seconds=t['known'],unknown_duration_seconds=t['unknown'],
        known_declared_demand_unit_time=str(t['known_demand']),unknown_declared_demand_unit_time=str(t['unknown_demand']),
        **{k+'_unit_time':dict(min=str(t[k][0]),max=str(t[k][1])) if t['known'] else None for k in METRICS})
def audit(q):
    exact(q,('grid','envelope','mask'));check(q['mask']=='unique_on_grid_only')
    grid,env=q['grid'],q['envelope']
    exact(grid,('request','receipt_sha256'));exact(env,('request','receipt_sha256','units','binding_sha256'))
    check(is_digest(grid['receipt_sha256']) and is_digest(env['receipt_sha256']) and is_digest(env['binding_sha256']))
    u=env['units'];exact(u,('duration','demand'));check(u['duration']=='seconds')
    label=u['demand'];check(type(label) is str and bool(label.strip()) and len(label.encode('utf-8','strict'))<=128 and not any(unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') for c in label))
    check(digest(dict(units=u,request=env['request']))==env['binding_sha256'])
    g=grid['request'];a=env['request'];exact(g,('start','end','step_seconds','observations'));exact(a,('window','intervals','schedule'))
    check(type(g['observations']) is list and len(g['observations'])<=4096)
    check(type(a['intervals']) is list and len(a['intervals'])<=128 and type(a['schedule']) is list and len(a['schedule'])<=64)
    actual_g=G.coverage(**g);check(digest(actual_g)==grid['receipt_sha256'])
    length,buckets,bucket_counts=grid_model(g,actual_g)
    check(a['window']==[0,length] and type(a['window']) is list and all(type(x) is int for x in a['window']))
    actual_a=A.audit(a);check(digest(actual_a)==env['receipt_sha256'] and all(actual_a['conservation'].values()))
    # Independent clipped elementary cell partition. No dense unit expansion.
    points={0,length}
    for l,r,c in buckets:points.update((l,r))
    for row in a['intervals']:
        l=max(0,row['start']);r=min(length,row['end'])
        if l<r:points.update((l,r))
    for row in a['schedule']:points.update((row['start'],row['end']))
    cuts=sorted(points);check(len(cuts)-1<=512)
    matrix={c:{s:[0,0] for s in STATES} for c in CLASSES};tot={c:empty_counts() for c in CLASSES}
    overall=empty_counts();stat=collections.Counter();peak=0;cells=[];j=0;i=0
    prior=actual_a['segments'];covered=[0]*len(prior)
    for l,r in zip(cuts,cuts[1:]):
        check(l<r);n=r-l
        while i<len(buckets) and buckets[i][1]<=l:i+=1
        check(i<len(buckets) and buckets[i][0]<=l<r<=buckets[i][1]);c=buckets[i][2]
        active=[row for row in a['intervals'] if row['start']<=l<row['end']]
        d=sum(row['weight'] for row in active);zero=sum(row['weight']==0 for row in active)
        caps=[(z['min_capacity'],z['max_capacity']) for z in a['schedule'] if z['start']<=l<z['end']];check(len(caps)<=1)
        cap=caps[0] if caps else None
        if cap is None:s='unknown'
        else:
            lo,hi=cap;s=STATES[0 if d>hi else 1 if d>lo else 2]
        # Verify direct cell arithmetic against actual original A segment.
        while j<len(prior) and prior[j]['end']<=l:j+=1
        check(j<len(prior));v=prior[j]
        check(v['start']<=l<r<=v['end'] and v['load']==d and v['active_count']==len(active) and v['zero_weight_count']==zero and v['status']==s and v['capacity']==(dict(min=cap[0],max=cap[1]) if cap else None))
        covered[j]+=n
        stat[s]+=n;stat['idle']+=n*(d==0);stat['empty']+=n*(len(active)==0);stat['zero_weight_only']+=n*(d==0 and len(active)>0);peak=max(peak,d)
        matrix[c][s][0]+=n;matrix[c][s][1]+=d*n
        accum(tot[c],n,d,cap);accum(overall,n,d,cap)
        cells.append(dict(start_offset_seconds=l,end_offset_seconds=r,bucket_ordinal=i,grid_class=c,envelope_status=s,declared_load=d,capacity_bounds=dict(min=cap[0],max=cap[1]) if cap else None))
    check(covered==[v['end']-v['start'] for v in prior])
    # Full-envelope conservation, separate unknown and known bounds.
    dur=actual_a['durations'];ut=actual_a['unit_time']
    check(sum(r-l for l,r in zip(cuts,cuts[1:]))==length==dur['window']==overall['known']+overall['unknown'])
    check((overall['known'],overall['unknown'])==(dur['known'],dur['unknown']) and peak==actual_a['peak_load'])
    check(all(stat[s]==dur[s] for s in STATES+('idle','empty','zero_weight_only')) and stat['guaranteed_overload']+stat['possible_only_overload']==dur['possible_overload'])
    check(ut['known_demand']==str(overall['known_demand']) and ut['unknown_demand']==str(overall['unknown_demand']))
    check(ut['demand_inside']==str(overall['known_demand']+overall['unknown_demand']))
    raw=sum((z['end']-z['start'])*z['weight'] for z in a['intervals']);check(ut['demand_raw']==str(raw) and ut['demand_outside']==str(raw-int(ut['demand_inside'])))
    summary(overall)
    check(all(ut[k]==(dict(min=str(overall[k][0]),max=str(overall[k][1])) if overall['known'] else None) for k in METRICS))
    by={c:summary(tot[c]) for c in CLASSES}
    for c in CLASSES:
        check(by[c]['duration_seconds']==sum(v[0] for v in matrix[c].values())==sum(r-l for l,r,k in buckets if k==c))
    check(all(sum(matrix[c][s][0] for c in CLASSES)==stat[s] for s in STATES))
    for c,t in tot.items():
        check(sum(matrix[c][s][0] for s in STATES if s!='unknown')==t['known'])
        check(matrix[c]['unknown']==[t['unknown'],t['unknown_demand']])
        check(sum(matrix[c][s][1] for s in STATES if s!='unknown')==t['known_demand'])
    check(all(sum(t[k] for t in tot.values())==overall[k] for k in ('known','unknown','known_demand','unknown_demand')))
    check(all(sum(t[k][j] for t in tot.values())==overall[k][j] for k in METRICS for j in range(2)))
    result=dict(schema='pocket.lattice.l09.grid_envelope_alignment.v1',
        scope='Exact declared envelope arithmetic intersected with caller unique-grid-timestamp membership mask. A timestamp does not establish full bucket observation or measured capacity/load.',
        input_sha256=digest(q),grid_receipt_sha256=digest(actual_g),envelope_receipt_sha256=digest(actual_a),envelope_binding_sha256=env['binding_sha256'],units=u,
        mask=q['mask'],window_duration_seconds=length,bucket_counts=bucket_counts,duplicate_on_grid_observations=actual_g['duplicate_on_grid_observations'],
        off_grid_observations=actual_g['off_grid_observations'],out_of_window_observations=actual_g['out_of_window_observations'],
        cross_partition={c:{s:dict(duration_seconds=v[0],declared_demand_unit_time=str(v[1])) for s,v in matrix[c].items()} for c in CLASSES},
        by_grid_class=by,unique_on_grid_mask=by['unique_on_grid'],cells=cells,
        actual_capacity_measured=False,actual_load_measured=False,source_completeness_verified=False,resource_allocation_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=A._pairs,parse_int=A._integer,parse_float=A._forbidden,parse_constant=A._forbidden)
        result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,RuntimeError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
