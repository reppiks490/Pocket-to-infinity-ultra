"""Exact bounded additive consequence feasibility for hypothetical whole-group choices."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l02/resolution-preview/resolution_preview.py',7430,'110165b77815a222a8282a055e27bcabe42d037eb933b739286a4bb52711eac3'),
('portable_lattice/l02/three-way/three_way.py',5242,'5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'),
('portable_lattice/l02/multiset_delta.py',7866,'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'),
('portable_lattice/l02/replay/replay_delta.py',6627,'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact conflict consequence feasibility request."}}\n'
SIDES=('base','left','right')
MAX_WIRE=524288
MAX_OUTPUT=1048576
MAX_ROWS_TOTAL=300
MAX_CANONICAL_BYTES_TOTAL=262144
MAX_CONFLICTS=8
MAX_CONSTRAINTS=8
KINDS=('null','boolean','integer','real','string')
def check(v):
    if not v:raise ValueError('invalid feasibility request')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8','strict')
def h(v):return hashlib.sha256(canon(v)).hexdigest()
def is_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None

def _load():
    # Verify complete fixed source closure before activating B. B itself
    # preflights its literal A and base/replay imports and compiles the exact
    # verified same bytes (the nested read is independently hash-checked).
    saved=[]
    for rel,size,pin in PINS:
        path=ROOT/rel
        with path.open('rb') as f:source=f.read(size+1)
        check(len(source)==size and hashlib.sha256(source).hexdigest()==pin)
        saved.append((path,source))
    path,source=saved[0];name='_lattice_l02_v3_c_reviewed_resolution'
    check(name not in sys.modules)
    m=types.ModuleType(name);m.__file__=str(path)
    sys.modules[name]=m
    exec(compile(source,str(path),'exec',dont_inherit=True),m.__dict__)
    return m
try:B=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
A=B.old
l02=B.l02
l02r=B.l02r

def constraints(raw):
    check(type(raw) is list and 1<=len(raw)<=MAX_CONSTRAINTS)
    out=[];seen=set()
    for c in raw:
        check(type(c) is dict)
        metric=c.get('metric')
        check(type(metric) is str and metric in ('row_count','field_present','field_nonnull','field_type_count'))
        required={'metric','min','max'}
        if metric!='row_count':required.add('field')
        if metric=='field_type_count':required.add('kind')
        exact(c,required)
        check(type(c['min']) is int and type(c['max']) is int and 0<=c['min']<=c['max']<=MAX_ROWS_TOTAL)
        if 'field' in c:l02._bounded_text(c['field'],l02.MAX_KEY_BYTES,'field')
        if 'kind' in c:check(type(c['kind']) is str and c['kind'] in KINDS)
        token=canon(c);check(token not in seen);seen.add(token);out.append(c)
    return out
def kind(v):return {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def measure(counter,cs):
    totals=[0]*len(cs)
    for token,n in counter.items():
        r=json.loads(token)
        for i,c in enumerate(cs):
            m=c['metric'];key=c.get('field')
            if m=='row_count':yes=True
            elif m=='field_present':yes=key in r
            elif m=='field_nonnull':yes=key in r and r[key] is not None
            else:yes=key in r and kind(r[key])==c['kind']
            totals[i]+=n*yes
    return tuple(totals)
def audit(req):
    exact(req,('base','left','right','key_fields','snapshot_sha256','receipt_sha256','constraints'))
    cs=constraints(req['constraints']);keys=req['key_fields'];snapshots=[req[s] for s in SIDES]
    check(all(type(r) is list for r in snapshots) and sum(map(len,snapshots))<=MAX_ROWS_TOTAL)
    check(sum(len(canon(r)) for rows in snapshots for r in rows)<=MAX_CANONICAL_BYTES_TOTAL)
    # Full reviewed A independently validates every row and recomputes its
    # original conservative conflict receipt. Supplied hashes are bindings.
    prior=A.preview(*snapshots,keys)
    check(is_digest(req['receipt_sha256']) and h(prior)==req['receipt_sha256'])
    exact(req['snapshot_sha256'],SIDES)
    check(all(is_digest(v) for v in req['snapshot_sha256'].values()))
    actual={s:h(A._tokens(l02r._row_counter(rows,keys))) for s,rows in zip(SIDES,snapshots)}
    check(actual==req['snapshot_sha256'])
    groups={g['key_sha256']:g for g in prior['groups']};check(len(groups)==len(prior['groups']))
    indexed=[];fields=set();remaining=l02.MAX_BYTES
    for rows in snapshots:
        g,remaining=l02._index(rows,keys,fields,remaining);indexed.append(g)
    fixed=collections.Counter();alternatives=[];empty=collections.Counter()
    for key in sorted(set().union(*indexed)):
        kh=h(json.loads(key));g=groups[kh]
        counters=tuple(s.get(key,empty) for s in indexed)
        check(g['counts']=={s:sum(t.values()) for s,t in zip(SIDES,counters)})
        check(g['row_multiset_sha256']=={s:h(A._tokens(t)) for s,t in zip(SIDES,counters)})
        if g['status']=='conflict':
            alternatives.append((kh,h(g),counters,tuple(measure(t,cs) for t in counters)))
        else:
            i={'unchanged':0,'same_change':1,'left_only':1,'right_only':2}[g['status']];chosen=counters[i]
            check(g['selected_count']==sum(chosen.values()) and g['selected_multiset_sha256']==h(A._tokens(chosen)))
            fixed.update(chosen)
    n=len(alternatives);check(n==prior['group_counts']['conflict'] and n<=MAX_CONFLICTS)
    base=measure(fixed,cs);cnt=0;per=[0]*len(cs);lo=[None]*len(cs);hi=[None]*len(cs);witness=None
    for combo in itertools.product(range(3),repeat=n):
        vals=[base[i]+sum(g[3][choice][i] for g,choice in zip(alternatives,combo)) for i in range(len(cs))]
        matches=[c['min']<=v<=c['max'] for c,v in zip(cs,vals)]
        for i,v in enumerate(vals):
            lo[i]=v if lo[i] is None else min(lo[i],v);hi[i]=v if hi[i] is None else max(hi[i],v);per[i]+=matches[i]
        if all(matches):
            cnt+=1
            if witness is None:witness=(combo,vals)
    proof=None
    if witness is not None:
        combo,values=witness
        decisions=[dict(key_sha256=g[0],group_sha256=g[1],choice=SIDES[i]) for g,i in zip(alternatives,combo)]
        b_request={k:req[k] for k in ('base','left','right','key_fields','snapshot_sha256','receipt_sha256')}
        # This is a mathematical witness input to a fixed local B proof, not a
        # caller choice, actual resolution, recommendation or mutation.
        b_request['choices']=decisions
        resolved=B.resolve(b_request)
        combined=fixed.copy()
        for g,i in zip(alternatives,combo):combined.update(g[2][i])
        merged=A._tokens(combined)
        check(canon(merged)==canon(resolved['merged_rows']) and h(merged)==resolved['merged_multiset_sha256'])
        check(list(measure(l02r._row_counter(resolved['merged_rows'],keys),cs))==values)
        check(all(x['inverse_verified'] for x in resolved['merged_verification'].values()))
        proof=dict(choices=decisions,constraint_values=values,merged_count=len(merged),merged_multiset_sha256=h(merged),merged_verification=resolved['merged_verification'],reviewed_b_full_receipt_sha256=h(resolved),hypothetical_only=True)
    combinations=3**n
    result=dict(schema='pocket.lattice.l02.conflict_feasibility.v1',
        scope='Hypothetical explicit whole typed-key group choices; counts are choice combinations not distinct datasets. No actual resolution, automatic choice, row echo, mutation, inference, or source truth.',
        snapshot_sha256=actual,receipt_sha256=h(prior),constraints_sha256=h(cs),input_sha256=h(req),
        conflict_group_count=n,choice_combination_count=combinations,satisfying_combination_count=cnt,nonsatisfying_combination_count=combinations-cnt,
        classification='feasible' if cnt else 'infeasible',each_constraint_individually_attainable_jointly_impossible=bool(not cnt and all(per)),
        constraints=[dict(constraint=c,minimum=lo[i],maximum=hi[i],satisfying_combination_count=per[i]) for i,c in enumerate(cs)],
        hypothetical_witness=proof,actual_resolution_performed=False,automatically_selected_resolution=False,raw_merged_rows_disclosed=False)
    check(len(canon(result))<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=l02._object,parse_int=l02._integer,parse_float=l02._real,parse_constant=l02._constant)
        result=audit(req)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):
        sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
