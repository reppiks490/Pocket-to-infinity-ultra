"""Exact typed aggregate invariance under globally and nomination-feasible choices."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l02/partial-choice-obstruction/partial_choice_obstruction.py', 10632, 'eab40938c7f8037cb88914d07b34a0f69b6e2828a95387846bf2e7f741f10d93'),
('portable_lattice/l02/choice-influence/choice_influence.py', 9103, 'ac7e1aee59999378fdf9ecef740789425a439b7f048a2432d7793c561d4805d3'),
('portable_lattice/l02/constraint-cores/constraint_cores.py', 7776, 'ae6124223e540d5da61f1610f13fce367048acc9dd311c144678c824c35e2508'),
('portable_lattice/l02/conflict-feasibility/conflict_feasibility.py', 9130, '2e60165c7996c5fa9eeb7cac09b8f45207ced79d10173a48264a02172b31ead9'),
('portable_lattice/l02/three-way/three_way.py', 5242, '5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'),
('portable_lattice/l02/resolution-preview/resolution_preview.py', 7430, '110165b77815a222a8282a055e27bcabe42d037eb933b739286a4bb52711eac3'),
('portable_lattice/l02/replay/replay_delta.py', 6627, '7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'),
('portable_lattice/l02/multiset_delta.py', 7866, 'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'),
)
SIDES=('base','left','right')
KINDS={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
MAX_WIRE=524288
MAX_OUTPUT=262144
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected exact bounded aggregate invariance request."}}\n'
def check(ok):
    if not ok:raise ValueError('invalid aggregate invariance')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8','strict')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def load():
    held=[]
    for rel,size,sha in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==sha)
        held.append((p,b))
    # Entire fixed closure is preflighted. F and its descendants independently
    # pin and compile their own same checked bytes, never caller imports.
    p,b=held[0];name='_lattice_l02_v3_g_reviewed_obstruction'
    check(name not in sys.modules);m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:F=load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
C=F.C
def predicates(raw):
    check(type(raw) is list and 1<=len(raw)<=2)
    seen=set();out=[]
    for p in raw:
        check(type(p) is dict and type(p.get('kind')) is str)
        k=p['kind'];check(k in ('literal','missing','null'))
        C.exact(p,('field','kind','value') if k=='literal' else ('field','kind'))
        C.l02._bounded_text(p['field'],C.l02.MAX_KEY_BYTES,'field');check(bool(p['field']))
        if k=='literal':
            check(p['value'] is not None);C.l02._validate_scalar(p['value'])
        token=canon(p);check(token not in seen);seen.add(token)
        out.append((p['field'],k,canon(p['value']) if k=='literal' else None))
    return out
def grouping(snapshots,keys,a):
    # Reconstruct from supplied original rows rather than reuse F's private
    # grouping or any hypothetical resolution witness.
    indexed=[]
    for s in snapshots:
        d=collections.defaultdict(collections.Counter)
        for r in s:d[canon([r[k] for k in keys])][canon(r)]+=1
        indexed.append(d)
    expected={g['key_sha256']:g for g in a['groups']}
    check(len(expected)==len(a['groups']))
    fixed=[];groups=[];seen=set()
    for k in sorted(set().union(*indexed)):
        kh=hashlib.sha256(k).hexdigest();check(kh in expected and kh not in seen);seen.add(kh)
        b,l,r=[x.get(k,collections.Counter()) for x in indexed]
        g=expected[kh];gs=[sorted(t.elements()) for t in (b,l,r)]
        check(g['counts']==dict(zip(SIDES,map(len,gs))))
        check(g['row_multiset_sha256']=={s:digest([json.loads(t) for t in v]) for s,v in zip(SIDES,gs)})
        if b==l==r:status='unchanged';selected=gs[0]
        elif l==r:status='same_change';selected=gs[1]
        elif b==l:status='right_only';selected=gs[2]
        elif b==r:status='left_only';selected=gs[1]
        else:status='conflict';selected=None
        check(g['status']==status)
        if selected is None:
            check(g['selected_count'] is None and g['selected_multiset_sha256'] is None)
            groups.append((kh,digest(g),gs))
        else:
            check(g['selected_count']==len(selected) and g['selected_multiset_sha256']==digest([json.loads(t) for t in selected]))
            fixed.extend(selected)
    check(seen==set(expected));return fixed,groups
def metric(rows,c):
    m=c['metric']
    if m=='row_count':return len(rows)
    key=c['field']
    if m=='field_present':return sum(key in r for r in rows)
    if m=='field_nonnull':return sum(key in r and r[key] is not None for r in rows)
    check(m=='field_type_count')
    return sum(key in r and KINDS[type(r[key])]==c['kind'] for r in rows)
def predicate_count(rows,p):
    key,kind,token=p
    if kind=='missing':return sum(key not in r for r in rows)
    if kind=='null':return sum(key in r and r[key] is None for r in rows)
    return sum(key in r and canon(r[key])==token for r in rows)
def describe(frequencies,n):
    total=sum(frequencies.values())
    return dict(feasible_combination_count=total,
        joint_count_distribution=[dict(counts=list(k),combination_count=v) for k,v in sorted(frequencies.items())],
        predicate_bounds=[dict(min=min(k[i] for k in frequencies),max=max(k[i] for k in frequencies),invariant=len({k[i] for k in frequencies})==1) for i in range(n)] if total else None,
        joint_invariant=len(frequencies)==1 if total else None)
def audit(q):
    C.exact(q,('base','left','right','key_fields','snapshot_sha256','receipt_sha256','constraints','feasibility_sha256','cores_sha256','influence_sha256','nominations','obstruction_sha256','predicates'))
    check(C.is_digest(q['obstruction_sha256']))
    pred=predicates(q['predicates'])
    f_req={k:v for k,v in q.items() if k not in ('obstruction_sha256','predicates')}
    f=F.audit(f_req);check(digest(f)==q['obstruction_sha256'])
    # F actual audits E/D/C/A and all nomination counts; verify independent
    # original rows against actual A receipt before our own enumeration.
    snapshots=[q[s] for s in SIDES];a=C.A.preview(*snapshots,q['key_fields']);check(digest(a)==q['receipt_sha256'])
    fixed,groups=grouping(snapshots,q['key_fields'],a)
    n=len(groups);check(n<=4 and n==a['group_counts']['conflict']==f['conflict_group_count'] and 3**n==f['choice_combination_count'])
    notes={x['key_sha256']:(x['group_sha256'],SIDES.index(x['choice'])) for x in q['nominations']}
    check(len(notes)==len(q['nominations']))
    known={g[0]:g[1] for g in groups}
    check(all(k in known and known[k]==v[0] for k,v in notes.items()))
    all_counts=collections.Counter();nom_counts=collections.Counter();seen=0
    for combo in itertools.product(range(3),repeat=n):
        seen+=1
        rows=[json.loads(t) for t in fixed+[t for g,s in zip(groups,combo) for t in g[2][s]]]
        if not all(c['min']<=metric(rows,c)<=c['max'] for c in q['constraints']):continue
        values=tuple(predicate_count(rows,p) for p in pred)
        all_counts[values]+=1
        if all(g[0] not in notes or notes[g[0]][1]==i for g,i in zip(groups,combo)):nom_counts[values]+=1
    check(seen==3**n)
    check(sum(all_counts.values())==f['globally_feasible_combination_count'])
    check(sum(nom_counts.values())==f['nominated_feasible_combination_count'])
    check(all(v<=all_counts[k] for k,v in nom_counts.items()))
    result=dict(schema='pocket.lattice.l02.aggregate_invariance.v1',
        scope='Exact occurrence counts of supplied typed predicates over feasible hypothetical whole-group side combinations, not distinct datasets or probabilities. No selected rows, literal values, recommendations or actual resolution.',
        input_sha256=digest(q),snapshot_sha256=f['snapshot_sha256'],receipt_sha256=f['receipt_sha256'],feasibility_sha256=f['feasibility_sha256'],cores_sha256=f['cores_sha256'],influence_sha256=f['influence_sha256'],obstruction_sha256=digest(f),constraints_sha256=f['constraints_sha256'],nominations_sha256=f['nominations_sha256'],predicates_sha256=digest(q['predicates']),
        predicate_count=len(pred),conflict_group_count=n,choice_combination_count=seen,classification=f['classification'],global_=describe(all_counts,len(pred)),nominated=describe(nom_counts,len(pred)),
        actual_resolution_performed=False,automatic_choice_performed=False,raw_merged_rows_disclosed=False)
    result['global']=result.pop('global_')
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=C.l02._object,parse_int=C.l02._integer,parse_float=C.l02._real,parse_constant=C.l02._constant)
        result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
