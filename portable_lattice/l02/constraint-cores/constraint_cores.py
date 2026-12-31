"""Bounded exact infeasible core and maximal feasible constraint-set diagnostics."""
import collections
import hashlib
import itertools
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l02/conflict-feasibility/conflict_feasibility.py',9130,'2e60165c7996c5fa9eeb7cac09b8f45207ced79d10173a48264a02172b31ead9'),
('portable_lattice/l02/resolution-preview/resolution_preview.py',7430,'110165b77815a222a8282a055e27bcabe42d037eb933b739286a4bb52711eac3'),
('portable_lattice/l02/three-way/three_way.py',5242,'5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'),
('portable_lattice/l02/multiset_delta.py',7866,'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'),
('portable_lattice/l02/replay/replay_delta.py',6627,'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact conflict constraint-core request."}}\n'
SIDES=('base','left','right')
MAX_CONFLICTS=4
MAX_WIRE=524288
MAX_OUTPUT=262144
KINDS={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid core request')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8','strict')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def _load():
    # Every literal source is checked before activating C; C and B independently
    # repeat their closure checks and compile only the exact checked bytes.
    saved=[]
    for rel,size,sha in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==sha)
        saved.append((p,b))
    p,b=saved[0];name='_lattice_l02_v3_d_reviewed_feasibility'
    check(name not in sys.modules)
    m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__)
    return m
try:C=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def whole_groups(snapshots,keys):
    # Independent representation: each canonical typed key maps to a sorted
    # list of entire row tokens, not the producer's row-counter/index helper.
    groups=[]
    for rows in snapshots:
        g=collections.defaultdict(list)
        for row in rows:g[canon([row[k] for k in keys])].append(canon(row))
        groups.append({k:tuple(sorted(v)) for k,v in g.items()})
    fixed=[];alternatives=[]
    for key in sorted(set().union(*groups)):
        b,l,r=(g.get(key,()) for g in groups)
        if b==l==r:fixed.extend(b)
        elif l==r:fixed.extend(l)
        elif l==b:fixed.extend(r)
        elif r==b:fixed.extend(l)
        else:alternatives.append((b,l,r))
    return fixed,alternatives

def count_metric(rows,c):
    metric=c['metric']
    if metric=='row_count':return len(rows)
    field=c['field']
    if metric=='field_present':return sum(field in r for r in rows)
    if metric=='field_nonnull':return sum(field in r and r[field] is not None for r in rows)
    return sum(field in r and KINDS[type(r[field])]==c['kind'] for r in rows)

def audit(req):
    C.exact(req,('base','left','right','key_fields','snapshot_sha256','receipt_sha256','constraints','feasibility_sha256'))
    cs=C.constraints(req['constraints']);keys=req['key_fields'];ss=[req[s] for s in SIDES]
    check(all(type(x) is list for x in ss) and sum(map(len,ss))<=C.MAX_ROWS_TOTAL)
    check(sum(len(canon(r)) for rows in ss for r in rows)<=C.MAX_CANONICAL_BYTES_TOTAL)
    # Refuse over-cap before running C's larger enumeration. Actual A validates
    # row/key domains; actual C then binds all source digests and full receipt.
    a=C.A.preview(*ss,keys)
    check(a['group_counts']['conflict']<=MAX_CONFLICTS and C.is_digest(req['receipt_sha256']) and digest(a)==req['receipt_sha256'])
    check(C.is_digest(req['feasibility_sha256']))
    c_req={k:v for k,v in req.items() if k!='feasibility_sha256'}
    prior=C.audit(c_req)
    check(digest(prior)==req['feasibility_sha256'])
    fixed,alternatives=whole_groups(ss,keys)
    n=len(alternatives);check(n==a['group_counts']['conflict']==prior['conflict_group_count'] and n<=MAX_CONFLICTS)
    m=len(cs);total=3**n;full=(1<<m)-1
    # Enumerate each complete whole-key choice combination and independently
    # evaluate the physical rows' exact typed metrics; retain only masks.
    masks=collections.Counter();lo=[None]*m;hi=[None]*m
    for combo in itertools.product(*alternatives):
        tokens=list(fixed)
        for group in combo:tokens.extend(group)
        rows=[json.loads(t) for t in tokens];mask=0
        for i,c in enumerate(cs):
            v=count_metric(rows,c)
            lo[i]=v if lo[i] is None else min(lo[i],v)
            hi[i]=v if hi[i] is None else max(hi[i],v)
            if c['min']<=v<=c['max']:mask|=1<<i
        masks[mask]+=1
    check(sum(masks.values())==total==prior['choice_combination_count'])
    counts=[sum(n for mask,n in masks.items() if (mask&s)==s) for s in range(full+1)]
    check(counts[0]==total and counts[full]==prior['satisfying_combination_count'])
    for i,x in enumerate(prior['constraints']):
        check(x['constraint']==cs[i] and counts[1<<i]==x['satisfying_combination_count'] and lo[i]==x['minimum'] and hi[i]==x['maximum'])
    check(prior['classification']==('feasible' if counts[full] else 'infeasible'))
    # Ordered by cardinality then lexicographic ordinals, independent of hash order.
    subsets=[tuple(s) for k in range(m+1) for s in itertools.combinations(range(m),k)]
    def state(s):return counts[sum(1<<i for i in s)]
    def item(s):return dict(constraint_ordinals=list(s),satisfying_combination_count=state(s))
    cores=[];maximal=[]
    for s in subsets:
        smaller=[s[:i]+s[i+1:] for i in range(len(s))]
        larger=[tuple(sorted(s+(i,))) for i in range(m) if i not in s]
        if state(s)==0 and all(state(t)>0 for t in smaller):
            cores.append(dict(item(s),proper_neighbor_counts=[item(t) for t in smaller]))
        if state(s)>0 and all(state(t)==0 for t in larger):
            maximal.append(dict(item(s),one_add_neighbor_counts=[item(t) for t in larger]))
    result=dict(schema='pocket.lattice.l02.constraint_cores.v1',
        scope='Exact hypothetical whole typed-key choice-combination counts for supplied constraints. Subset ordinals are zero-based input positions; counts are not distinct datasets. No choice output, repair, resolution, mutation, or source truth.',
        input_sha256=digest(req),snapshot_sha256=prior['snapshot_sha256'],receipt_sha256=digest(a),feasibility_sha256=digest(prior),constraints_sha256=digest(cs),
        conflict_group_count=n,choice_combination_count=total,satisfying_combination_count=counts[full],classification=prior['classification'],
        constraint_count=m,subset_count=len(subsets),subset_counts=[item(s) for s in subsets],
        minimal_infeasible_sets=cores,maximal_feasible_sets=maximal,
        actual_resolution_performed=False,automatic_choice_performed=False,raw_merged_rows_disclosed=False)
    check(len(canon(result))<=MAX_OUTPUT)
    return result

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=C.l02._object,parse_int=C.l02._integer,parse_float=C.l02._real,parse_constant=C.l02._constant)
        result=audit(req)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
