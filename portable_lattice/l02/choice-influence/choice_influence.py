"""Exact globally feasible whole-group side counts and pairwise compatibility."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import sys
import types
ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l02/constraint-cores/constraint_cores.py',7776,'ae6124223e540d5da61f1610f13fce367048acc9dd311c144678c824c35e2508'),
('portable_lattice/l02/conflict-feasibility/conflict_feasibility.py',9130,'2e60165c7996c5fa9eeb7cac09b8f45207ced79d10173a48264a02172b31ead9'),
('portable_lattice/l02/resolution-preview/resolution_preview.py',7430,'110165b77815a222a8282a055e27bcabe42d037eb933b739286a4bb52711eac3'),
('portable_lattice/l02/three-way/three_way.py',5242,'5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'),
('portable_lattice/l02/multiset_delta.py',7866,'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'),
('portable_lattice/l02/replay/replay_delta.py',6627,'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'))
MAX_WIRE=524288
MAX_OUTPUT=262144
MAX_GROUPS=4
SIDES=('base','left','right')
KINDS={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact group choice influence request."}}\n'
def check(v):
    if not v:raise ValueError('invalid choice influence')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8','strict')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def _load():
    # Full literal source closure verified before activating D from exact
    # bytes; its nested fixed C/B loaders independently reverify before use.
    saved=[]
    for rel,size,pin in PINS:
        path=ROOT/rel
        with path.open('rb') as f:raw=f.read(size+1)
        check(len(raw)==size and hashlib.sha256(raw).hexdigest()==pin)
        saved.append((path,raw))
    path,raw=saved[0];name='_lattice_l02_v3_e_reviewed_cores'
    check(name not in sys.modules);m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m
    exec(compile(raw,str(path),'exec',dont_inherit=True),m.__dict__);return m
try:D=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
C=D.C

def exact_groups(snapshots,keys,a):
    # Independently use full sorted row tokens by canonical typed key, and
    # check exact producer group identity, side multiplicity and digest.
    indexed=[]
    for rows in snapshots:
        by=collections.defaultdict(list)
        for row in rows:by[canon([row[k] for k in keys])].append(canon(row))
        indexed.append({k:tuple(sorted(v)) for k,v in by.items()})
    expected={g['key_sha256']:g for g in a['groups']}
    check(len(expected)==len(a['groups']))
    fixed=[];alternatives=[];seen=set()
    for key in sorted(set().union(*indexed)):
        kh=digest(json.loads(key));check(kh not in seen and kh in expected);seen.add(kh)
        groups=tuple(g.get(key,()) for g in indexed);b,l,r=groups;g=expected[kh]
        check(g['counts']=={s:len(x) for s,x in zip(SIDES,groups)})
        check(g['row_multiset_sha256']=={s:digest([json.loads(t) for t in x]) for s,x in zip(SIDES,groups)})
        if b==l==r:which='unchanged';chosen=b
        elif l==r:which='same_change';chosen=l
        elif b==l:which='right_only';chosen=r
        elif b==r:which='left_only';chosen=l
        else:which='conflict';chosen=None
        check(g['status']==which)
        if chosen is None:
            check(g['selected_count'] is None and g['selected_multiset_sha256'] is None)
            alternatives.append((kh,digest(g),groups))
        else:
            check(g['selected_count']==len(chosen) and g['selected_multiset_sha256']==digest([json.loads(t) for t in chosen]))
            fixed.extend(chosen)
    check(seen==set(expected))
    return fixed,alternatives

def metric(rows,c):
    if c['metric']=='row_count':return len(rows)
    f=c['field']
    if c['metric']=='field_present':return sum(f in r for r in rows)
    if c['metric']=='field_nonnull':return sum(f in r and r[f] is not None for r in rows)
    return sum(f in r and KINDS[type(r[f])]==c['kind'] for r in rows)

def audit(q):
    C.exact(q,('base','left','right','key_fields','snapshot_sha256','receipt_sha256','constraints','feasibility_sha256','cores_sha256'))
    check(C.is_digest(q['cores_sha256']))
    # Actual D validates cap, exact A receipt, C receipt, supplied snapshots
    # and all constraints, then independently audits every subset.
    d_req={k:v for k,v in q.items() if k!='cores_sha256'}
    d=D.audit(d_req);check(digest(d)==q['cores_sha256'])
    cs=q['constraints'];ss=[q[s] for s in SIDES];keys=q['key_fields']
    a=C.A.preview(*ss,keys);check(digest(a)==q['receipt_sha256'])
    fixed,groups=exact_groups(ss,keys,a);n=len(groups);m=len(cs);total=3**n
    check(n==a['group_counts']['conflict']==d['conflict_group_count'] and n<=MAX_GROUPS)
    check(total==d['choice_combination_count'] and m==d['constraint_count'])
    # Independently enumerate all complete hypothetical side combinations,
    # with entire row groups only. No actual choice set or rows are returned.
    masks=collections.Counter();accepted=0
    sidevals=[[[] for _ in SIDES] for _ in groups]
    pairs={(i,j):[[0]*3 for _ in SIDES] for i,j in itertools.combinations(range(n),2)}
    for choice in itertools.product(range(3),repeat=n):
        tokens=list(fixed)
        for g,c in zip(groups,choice):tokens.extend(g[2][c])
        rows=[json.loads(t) for t in tokens];values=tuple(metric(rows,c) for c in cs)
        mask=sum(1<<i for i,(c,v) in enumerate(zip(cs,values)) if c['min']<=v<=c['max'])
        masks[mask]+=1
        if mask!=(1<<m)-1:continue
        accepted+=1
        for i,c in enumerate(choice):sidevals[i][c].append(values)
        for (i,j),matrix in pairs.items():matrix[choice[i]][choice[j]]+=1
    check(sum(masks.values())==total and accepted==d['satisfying_combination_count'])
    # Check every exact D subset count, not only the full conjunction.
    check(len(d['subset_counts'])==2**m)
    seen=set()
    for item in d['subset_counts']:
        subset=tuple(item['constraint_ordinals']);check(subset not in seen and subset==tuple(sorted(set(subset))) and all(type(i) is int and 0<=i<m for i in subset));seen.add(subset)
        mask=sum(1<<i for i in subset)
        check(item['satisfying_combination_count']==sum(count for bits,count in masks.items() if bits&mask==mask))
    summaries=[]
    for i,(kh,gh,_) in enumerate(groups):
        sides={}
        for j,s in enumerate(SIDES):
            v=sidevals[i][j]
            sides[s]=dict(satisfying_combination_count=len(v),
                conditional_metric_bounds=[dict(min=min(x[k] for x in v),max=max(x[k] for x in v)) for k in range(m)] if v else None)
        check(sum(x['satisfying_combination_count'] for x in sides.values())==accepted)
        summaries.append(dict(key_sha256=kh,group_sha256=gh,sides=sides))
    pair_summaries=[]
    for (i,j),mat in pairs.items():
        check(sum(map(sum,mat))==accepted)
        check([sum(r) for r in mat]==[len(v) for v in sidevals[i]])
        check([sum(mat[r][c] for r in range(3)) for c in range(3)]==[len(v) for v in sidevals[j]])
        pair_summaries.append(dict(first_key_sha256=groups[i][0],first_group_sha256=groups[i][1],second_key_sha256=groups[j][0],second_group_sha256=groups[j][1],globally_feasible_pair_counts=mat))
    result=dict(schema='pocket.lattice.l02.choice_influence.v1',
        scope='Exact counts of hypothetical whole typed-key side combinations satisfying every supplied constraint, not distinct datasets or probabilities. Conditional metric bounds correspond to supplied constraint ordinals. No recommendation, selected full assignment, resolved rows, mutation or source truth.',
        input_sha256=digest(q),snapshot_sha256=d['snapshot_sha256'],receipt_sha256=d['receipt_sha256'],feasibility_sha256=d['feasibility_sha256'],cores_sha256=digest(d),constraints_sha256=d['constraints_sha256'],
        classification='feasible' if accepted else 'infeasible',conflict_group_count=n,constraint_count=m,choice_combination_count=total,satisfying_combination_count=accepted,
        checked_constraint_subset_count=len(seen),matrix_side_order=list(SIDES),groups=summaries,group_pairs=pair_summaries,
        actual_resolution_performed=False,automatic_choice_performed=False,raw_merged_rows_disclosed=False)
    check(result['classification']==d['classification'] and len(canon(result))+1<=MAX_OUTPUT)
    return result

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=C.l02._object,parse_int=C.l02._integer,parse_float=C.l02._real,parse_constant=C.l02._constant)
        result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
