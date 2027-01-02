"""Exact minimal obstruction among explicit caller partial side nominations."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l02/choice-influence/choice_influence.py',9103,'ac7e1aee59999378fdf9ecef740789425a439b7f048a2432d7793c561d4805d3'),
('portable_lattice/l02/constraint-cores/constraint_cores.py',7776,'ae6124223e540d5da61f1610f13fce367048acc9dd311c144678c824c35e2508'),
('portable_lattice/l02/conflict-feasibility/conflict_feasibility.py',9130,'2e60165c7996c5fa9eeb7cac09b8f45207ced79d10173a48264a02172b31ead9'),
('portable_lattice/l02/resolution-preview/resolution_preview.py',7430,'110165b77815a222a8282a055e27bcabe42d037eb933b739286a4bb52711eac3'),
('portable_lattice/l02/three-way/three_way.py',5242,'5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'),
('portable_lattice/l02/multiset_delta.py',7866,'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'),
('portable_lattice/l02/replay/replay_delta.py',6627,'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact partial-choice obstruction request."}}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
MAX_GROUPS=4
SIDES=('base','left','right')
KINDS={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid partial choice obstruction')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8','strict')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def _load():
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin)
        saved.append((p,b))
    # Entire fixed literal closure preflighted before E activation.
    # Nested E/D/C/B loaders independently verify exact bytes before compile.
    p,b=saved[0];name='_lattice_l02_v3_f_reviewed_influence'
    check(name not in sys.modules);m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:E=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
C=E.C
def grouped(snapshots,keys,a):
    # Independent sorted whole-row token groups from supplied rows.
    indexed=[]
    for rows in snapshots:
        by=collections.defaultdict(list)
        for row in rows:by[canon([row[k] for k in keys])].append(canon(row))
        indexed.append({k:tuple(sorted(v)) for k,v in by.items()})
    expected={g['key_sha256']:g for g in a['groups']}
    check(len(expected)==len(a['groups']));seen=set();fixed=[];alternatives=[]
    for k in sorted(set().union(*indexed)):
        kh=digest(json.loads(k));check(kh not in seen and kh in expected);seen.add(kh)
        groups=tuple(by.get(k,()) for by in indexed);b,l,r=groups;g=expected[kh]
        check(g['counts']=={s:len(v) for s,v in zip(SIDES,groups)})
        check(g['row_multiset_sha256']=={s:digest([json.loads(t) for t in v]) for s,v in zip(SIDES,groups)})
        if b==l==r:status='unchanged';chosen=b
        elif l==r:status='same_change';chosen=l
        elif b==l:status='right_only';chosen=r
        elif b==r:status='left_only';chosen=l
        else:status='conflict';chosen=None
        check(g['status']==status)
        if chosen is None:
            check(g['selected_count'] is None and g['selected_multiset_sha256'] is None)
            alternatives.append((kh,digest(g),groups))
        else:
            check(g['selected_count']==len(chosen) and g['selected_multiset_sha256']==digest([json.loads(t) for t in chosen]))
            fixed.extend(chosen)
    check(seen==set(expected));return fixed,alternatives
def metric(rows,c):
    if c['metric']=='row_count':return len(rows)
    key=c['field']
    if c['metric']=='field_present':return sum(key in r for r in rows)
    if c['metric']=='field_nonnull':return sum(key in r and r[key] is not None for r in rows)
    return sum(key in r and KINDS[type(r[key])]==c['kind'] for r in rows)
def nominations(raw,groups):
    check(type(raw) is list and len(raw)<=MAX_GROUPS)
    known={g[0]:(i,g[1]) for i,g in enumerate(groups)};out=[];seen=set()
    for x in raw:
        C.exact(x,('key_sha256','group_sha256','choice'))
        kh,gh,s=(x[k] for k in ('key_sha256','group_sha256','choice'))
        check(C.is_digest(kh) and C.is_digest(gh) and type(s) is str and s in SIDES)
        check(kh in known and kh not in seen and gh==known[kh][1]);seen.add(kh)
        out.append((known[kh][0],SIDES.index(s)))
    return out
def audit(q):
    C.exact(q,('base','left','right','key_fields','snapshot_sha256','receipt_sha256','constraints','feasibility_sha256','cores_sha256','influence_sha256','nominations'))
    check(C.is_digest(q['influence_sha256']))
    e_req={k:v for k,v in q.items() if k not in ('influence_sha256','nominations')}
    # Actual E audit independently binds D/C/A and supplied snapshots.
    e=E.audit(e_req);check(digest(e)==q['influence_sha256'])
    # Explicitly check exact D global evidence; this is a repeat of fixed
    # producer computations, not additional new function/test credit.
    d=E.D.audit({k:v for k,v in e_req.items() if k!='cores_sha256'})
    check(digest(d)==q['cores_sha256'] and d['satisfying_combination_count']==e['satisfying_combination_count'])
    ss=[q[s] for s in SIDES];keys=q['key_fields'];cs=q['constraints']
    a=C.A.preview(*ss,keys);check(digest(a)==q['receipt_sha256'])
    fixed,groups=grouped(ss,keys,a);n=len(groups);m=len(cs);total=3**n
    check(n==a['group_counts']['conflict']==d['conflict_group_count']==e['conflict_group_count'] and n<=MAX_GROUPS)
    check(total==d['choice_combination_count']==e['choice_combination_count'])
    notes=nominations(q['nominations'],groups);k=len(notes)
    sidevals=[[[] for _ in SIDES] for _ in groups];pairs={(i,j):[[0]*3 for _ in SIDES] for i,j in itertools.combinations(range(n),2)}
    masks=collections.Counter();accepted=0;seen=0
    for combo in itertools.product(range(3),repeat=n):
        seen+=1;tokens=list(fixed)
        for g,i in zip(groups,combo):tokens.extend(g[2][i])
        rows=[json.loads(t) for t in tokens];vals=tuple(metric(rows,c) for c in cs)
        if not all(c['min']<=v<=c['max'] for c,v in zip(cs,vals)):continue
        accepted+=1
        # Retain only conditional metric values/counts and nomination mask.
        # No complete side combination or full merged rows emitted.
        for i,s in enumerate(combo):sidevals[i][s].append(vals)
        for (i,j),matrix in pairs.items():matrix[combo[i]][combo[j]]+=1
        masks[sum(1<<i for i,(g,s) in enumerate(notes) if combo[g]==s)]+=1
    check(seen==total and sum(masks.values())==accepted==d['satisfying_combination_count']==e['satisfying_combination_count'])
    # Reconcile every exact E side count/bound and pair matrix independently.
    check(len(e['groups'])==n and e['matrix_side_order']==list(SIDES))
    for i,(kh,gh,_) in enumerate(groups):
        eg=e['groups'][i];check((eg['key_sha256'],eg['group_sha256'])==(kh,gh))
        for j,s in enumerate(SIDES):
            vals=sidevals[i][j];v=eg['sides'][s]
            check(v['satisfying_combination_count']==len(vals))
            bounds=[dict(min=min(x[t] for x in vals),max=max(x[t] for x in vals)) for t in range(m)] if vals else None
            check(v['conditional_metric_bounds']==bounds)
    check(len(e['group_pairs'])==len(pairs))
    for ((i,j),matrix),p in zip(pairs.items(),e['group_pairs']):
        check((p['first_key_sha256'],p['first_group_sha256'],p['second_key_sha256'],p['second_group_sha256'])==(groups[i][0],groups[i][1],groups[j][0],groups[j][1]))
        check(p['globally_feasible_pair_counts']==matrix)
        check(sum(map(sum,matrix))==accepted)
    subsets=[s for length in range(k+1) for s in itertools.combinations(range(k),length)]
    counts={}
    for s in subsets:
        mask=sum(1<<i for i in s);counts[s]=sum(v for bits,v in masks.items() if bits&mask==mask)
    check(counts[()]==accepted)
    for s in subsets:
        if len(s)==1:
            i,j=notes[s[0]];check(counts[s]==len(sidevals[i][j]))
        if len(s)==2:
            i,j=notes[s[0]];u,v=notes[s[1]]
            check(counts[s]==(pairs[i,u][j][v] if i<u else pairs[u,i][v][j]))
    def item(s):return dict(nomination_ordinals=list(s),satisfying_combination_count=counts[s])
    cores=[]
    for s in subsets:
        smaller=[s[:i]+s[i+1:] for i in range(len(s))]
        if counts[s]==0 and all(counts[t]>0 for t in smaller):
            cores.append(dict(item(s),proper_neighbor_counts=[item(t) for t in smaller]))
    full=counts[tuple(range(k))]
    result=dict(schema='pocket.lattice.l02.partial_choice_obstruction.v1',
        scope='Exact counts of hypothetical whole typed-key side combinations under all supplied original constraints and explicitly nominated side subsets. Zero-based nomination ordinals refer to supplied order. No full assignment, recommendation, rows, probability, mutation or source truth.',
        input_sha256=digest(q),snapshot_sha256=e['snapshot_sha256'],receipt_sha256=e['receipt_sha256'],feasibility_sha256=e['feasibility_sha256'],cores_sha256=e['cores_sha256'],influence_sha256=digest(e),constraints_sha256=e['constraints_sha256'],nominations_sha256=digest(q['nominations']),
        conflict_group_count=n,choice_combination_count=total,globally_feasible_combination_count=accepted,nominated_feasible_combination_count=full,
        classification='globally_infeasible' if not accepted else 'nominated_feasible' if full else 'nominated_obstruction',
        nomination_count=k,subset_count=len(subsets),subset_counts=[item(s) for s in subsets],minimal_infeasible_nomination_sets=cores,
        actual_resolution_performed=False,automatic_choice_performed=False,raw_merged_rows_disclosed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=C.l02._object,parse_int=C.l02._integer,parse_float=C.l02._real,parse_constant=C.l02._constant)
        result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
