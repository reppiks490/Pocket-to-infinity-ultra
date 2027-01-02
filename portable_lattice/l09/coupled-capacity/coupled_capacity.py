"""Exact bounded finite declared capacity coupling, no measurement or allocation."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
import types
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l09/capacity-envelope/envelope.py',9560,'787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89'),
('portable_lattice/l09/interval_ledger.py',6380,'8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'))
ERROR=b'{"error":"invalid_coupled_capacity"}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
MAX_INTERVALS=128
MAX_SCHEDULE=64
MAX_UNCERTAIN=6
MAX_COMBINATIONS=64
MAX_RULES=8
METRICS=('overload_duration','deficit_unit_time','unused_unit_time','capacity_unit_time')
def check(x):
    if not x:raise ValueError('invalid_coupled_capacity')
def exact(x,keys):check(type(x) is dict and set(x)==set(keys))
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def is_digest(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def _load():
    # Verify both fixed literal files before compiling A from exact checked
    # bytes. A independently verifies its fixed root before its activation.
    saved=[]
    for r,size,sha in PINS:
        p=ROOT/r
        with p.open('rb') as source:b=source.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==sha)
        saved.append((p,b))
    p,b=saved[0];m=types.ModuleType('_lattice_l09_coupled_reviewed_envelope');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__)
    return m
try:A=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def unit(v):
    check(type(v) is str and bool(v.strip()) and len(v.encode('utf-8','strict'))<=128)
    check(not any(unicodedata.category(c) in {'Cc','Cf','Cs','Zl','Zp'} for c in v))
def decimal(v):
    check(type(v) is str and re.fullmatch('0|[1-9][0-9]{0,39}',v) is not None)
    return int(v)
def options(schedule,raw):
    uncertain=[i for i,s in enumerate(schedule) if s['min_capacity']<s['max_capacity']]
    check(len(uncertain)<=MAX_UNCERTAIN and type(raw) is list and len(raw)==len(uncertain))
    chosen={}
    for x in raw:
        exact(x,('schedule_ordinal','values'));i=x['schedule_ordinal']
        check(type(i) is int and i in uncertain and i not in chosen)
        v=x['values'];s=schedule[i]
        check(type(v) is list and 1<=len(v)<=MAX_COMBINATIONS)
        check(all(type(k) is int and s['min_capacity']<=k<=s['max_capacity'] for k in v))
        check(v==sorted(set(v)));chosen[i]=v
    check(set(chosen)==set(uncertain))
    n=1
    for v in chosen.values():n*=len(v);check(n<=MAX_COMBINATIONS)
    return uncertain,[chosen.get(i,[s['min_capacity']]) for i,s in enumerate(schedule)],n
def rules(schedule,raw):
    check(type(raw) is list and len(raw)<=MAX_RULES);out=[];seen=set()
    for r in raw:
        check(type(r) is dict and r.get('kind') in ('equal','budget'));kind=r['kind']
        exact(r,('kind','ordinals') if kind=='equal' else ('kind','ordinals','min_unit_time','max_unit_time'))
        ids=r['ordinals'];check(type(ids) is list and (2 if kind=='equal' else 1)<=len(ids)<=len(schedule))
        check(all(type(i) is int and 0<=i<len(schedule) for i in ids) and ids==sorted(set(ids)))
        token=canonical(r);check(token not in seen);seen.add(token)
        if kind=='equal':out.append((kind,ids,None,None))
        else:
            lo,hi=decimal(r['min_unit_time']),decimal(r['max_unit_time']);check(lo<=hi)
            out.append((kind,ids,lo,hi))
    return out
def direct_cells(req,prior):
    # Independent elementary interval construction from supplied half-open
    # endpoints, not A's event sweep. Compare each exact A segment.
    lo,hi=req['window'];pts={lo,hi}
    for row in req['intervals']:
        a,b=max(lo,row['start']),min(hi,row['end'])
        if a<b:pts.update((a,b))
    for row in req['schedule']:pts.update((row['start'],row['end']))
    pts=sorted(pts);cells=[]
    for a,b in zip(pts,pts[1:]):
        active=[r for r in req['intervals'] if r['start']<=a<r['end']]
        load=sum(r['weight'] for r in active)
        s=next((i for i,r in enumerate(req['schedule']) if r['start']<=a<r['end']),None)
        cells.append((a,b,load,s,len(active),sum(r['weight']==0 for r in active)))
    check(len(cells)==len(prior['segments']))
    for (a,b,l,s,n,z),p in zip(cells,prior['segments']):
        cap=None if s is None else dict(min=req['schedule'][s]['min_capacity'],max=req['schedule'][s]['max_capacity'])
        check((a,b,l,n,z,cap)==(p['start'],p['end'],p['load'],p['active_count'],p['zero_weight_count'],p['capacity']))
    return cells
def qualifies(v,schedule,limits):
    for kind,ids,lo,hi in limits:
        if kind=='equal':
            if len({v[i] for i in ids})!=1:return False
        else:
            total=sum(v[i]*(schedule[i]['end']-schedule[i]['start']) for i in ids)
            if not lo<=total<=hi:return False
    return True
def metric_values(cells,capacities,known):
    if not known:return (None,)*4
    totals=[0]*4
    for a,b,load,i,_,_ in cells:
        if i is None:continue
        d=b-a;c=capacities[i]
        totals[0]+=d*(load>c);totals[1]+=d*max(0,load-c);totals[2]+=d*max(0,c-load);totals[3]+=d*c
    return tuple(totals)
def compare_fixed(rep,prior,metrics,known):
    check(all(rep['conservation'].values()) and rep['durations']['known']==known and rep['durations']['unknown']==prior['durations']['unknown'])
    for k in ('known_demand','unknown_demand','demand_inside','demand_raw','demand_outside'):check(rep['unit_time'][k]==prior['unit_time'][k])
    if not known:
        check(metrics==(None,)*4 and not rep['known_capacity_bounds_available'] and all(rep['unit_time'][k] is None for k in ('deficit','unused','capacity')))
        return
    check(rep['durations']['guaranteed_overload']==rep['durations']['possible_overload']==metrics[0])
    check(all(rep['unit_time'][k]==dict(min=str(v),max=str(v)) for k,v in zip(('deficit','unused','capacity'),metrics[1:])))
    check(int(rep['unit_time']['known_demand'])+metrics[2]==metrics[3]+metrics[1])
def audit(q):
    exact(q,('units','request','binding_sha256','receipt_sha256','choices','rules'))
    exact(q['units'],('duration','demand'))
    for x in q['units'].values():unit(x)
    check(is_digest(q['binding_sha256']) and is_digest(q['receipt_sha256']))
    check(digest(dict(units=q['units'],request=q['request']))==q['binding_sha256'])
    req=q['request'];exact(req,('window','intervals','schedule'))
    check(type(req['intervals']) is list and len(req['intervals'])<=MAX_INTERVALS and type(req['schedule']) is list and len(req['schedule'])<=MAX_SCHEDULE)
    prior=A.audit(req);check(digest(prior)==q['receipt_sha256'] and all(prior['conservation'].values()))
    ss=req['schedule'];uncertain,opts,total=options(ss,q['choices']);limits=rules(ss,q['rules'])
    cells=direct_cells(req,prior);known=prior['durations']['known'];unknown=prior['durations']['unknown']
    check(sum(b-a for a,b,_,i,_,_ in cells if i is not None)==known)
    check(sum(b-a for a,b,_,i,_,_ in cells if i is None)==unknown)
    check(sum((b-a)*l for a,b,l,i,_,_ in cells if i is not None)==int(prior['unit_time']['known_demand']))
    check(sum((b-a)*l for a,b,l,i,_,_ in cells if i is None)==int(prior['unit_time']['unknown_demand']))
    outer=None if not known else dict(overload_duration=dict(min=str(prior['durations']['guaranteed_overload']),max=str(prior['durations']['possible_overload'])),
        **{k+'_unit_time':prior['unit_time'][k] for k in ('deficit','unused','capacity')})
    states={};accepted=0;seen=0
    for values in itertools.product(*opts):
        seen+=1
        if not qualifies(values,ss,limits):continue
        v=metric_values(cells,values,known)
        if outer is not None:check(all(int(outer[k]['min'])<=m<=int(outer[k]['max']) for k,m in zip(METRICS,v)))
        fixed=dict(req,schedule=[dict(s,min_capacity=c,max_capacity=c) for s,c in zip(ss,values)])
        rep=A.audit(fixed);compare_fixed(rep,prior,v,known);accepted+=1
        if v not in states:
            states[v]=dict(combination_count=0,hypothetical_witness=[dict(schedule_ordinal=i,capacity=values[i]) for i in uncertain],fixed_receipt_sha256=digest(rep))
        states[v]['combination_count']+=1
    check(seen==total and sum(s['combination_count'] for s in states.values())==accepted)
    joint=[dict(metrics={k:None if x is None else str(x) for k,x in zip(METRICS,m)},**states[m]) for m in sorted(states)]
    bounds=attainable=simultaneous=None
    if known and accepted:
        bounds={k:dict(min=str(min(m[i] for m in states)),max=str(max(m[i] for m in states))) for i,k in enumerate(METRICS)}
        attainable={k:{edge:any(m[i]==int(outer[k][edge]) for m in states) for edge in ('min','max')} for i,k in enumerate(METRICS)}
        simultaneous={edge:any(all(m[i]==int(outer[k][edge]) for i,k in enumerate(METRICS)) for m in states) for edge in ('min','max')}
    result=dict(schema='pocket.lattice.l09.coupled_capacity.v1',scope='Exact finite caller-declared capacity combinations over known spans only; no inferred capacity, allocation, dispatch, or source truth.',
        input_sha256=digest(q),binding_sha256=q['binding_sha256'],receipt_sha256=digest(prior),units=q['units'],window=req['window'],
        known_duration=known,unknown_duration=unknown,known_demand_unit_time=prior['unit_time']['known_demand'],unknown_demand_unit_time=prior['unit_time']['unknown_demand'],
        uncertain_span_count=len(uncertain),candidate_combination_count=total,feasible_combination_count=accepted,rejected_combination_count=total-accepted,
        classification='feasible' if accepted else 'infeasible',fixed_replay_count=accepted,independent_bounds=outer,coupled_bounds=bounds,
        independent_extrema_attainable=attainable,all_independent_minima_jointly_attainable=None if simultaneous is None else simultaneous['min'],
        all_independent_maxima_jointly_attainable=None if simultaneous is None else simultaneous['max'],
        joint_attainable=joint,actual_capacity_measured=False,resource_allocation_performed=False)
    check(len(canonical(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=A._pairs,parse_int=A._integer,parse_float=A._forbidden,parse_constant=A._forbidden)
        output=canonical(audit(req))+b'\n'
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(output);return 0
if __name__=='__main__':raise SystemExit(main())
