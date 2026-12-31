"""Exact overlap of two explicit conditions on common prospective mass."""
import collections
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l08/prospective-mass/prospective_mass.py', 9447, 'a049de2c86ca3d1ef55cf5808805d1ae649b1a0749e46e58a7495dfeb36988f0'),
('portable_lattice/l08/common-mass/common_mass.py', 8339, '721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f'),
('portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py', 7688, '0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7'),
('portable_lattice/l08/crosswalk.py', 6323, 'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'),
)
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected exact bounded paired condition overlap request."}}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
KINDS={bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid condition overlap')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def load():
    held=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin);held.append((p,b))
    # Fixed source closure preflighted before activation, D/C/B nested
    # checked-byte loaders also verify their own fixed sources.
    p,b=held[0];m=types.ModuleType('_lattice_l08_f_reviewed_prospective');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:D=load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def typed(v):
    k=KINDS.get(type(v));check(k is not None)
    if type(v) is float:check(math.isfinite(v) and not (v==0.0 and math.copysign(1.0,v)<0))
    if type(v) is str:check(len(v.encode('utf-8','strict'))<=512)
    if type(v) is int:check(v.bit_length()<=2048)
    return (k,v)
def tag(k):return dict(type=k[0],value=str(k[1]) if k[0]=='integer' else k[1])
def mass(v):check(type(v) is int and 0<=v<1<<63);return v
def vocab(v):
    check(type(v) is list and 1<=len(v)<=6)
    s={typed(x) for x in v};check(len(s)==len(v));return s
def mapping(v,src):
    exact(v,('source_vocab','target_vocab','selected_version','cardinality','edges'))
    check(vocab(v['source_vocab'])==src and v['cardinality']=='many_to_one')
    dst=vocab(v['target_vocab']);out={}
    check(type(v['edges']) is list and len(v['edges'])==len(src))
    for e in v['edges']:
        exact(e,('source','target','version'));k,t=typed(e['source']),typed(e['target'])
        check(k in src and k not in out and t in dst and e['version']==v['selected_version']);out[k]=t
    check(set(out)==src and set(out.values())==dst)
    return out,sorted(dst)
def project(v,src,m,dst):
    # Independent forward sum by target preimage, not D's projection helper.
    vals=tuple(sum(n for k,n in zip(src,v) if m[k]==t) for t in dst)
    check(sum(vals)==sum(v));return vals
STRATA=('neither','first_only','second_only','both')
def conds(raw,src):
    check(type(raw) is list and len(raw)<=2);out={}
    for x in raw:
        exact(x,('category','lower','upper'));k=typed(x['category']);lo,hi=mass(x['lower']),mass(x['upper'])
        check(k in src and k not in out and lo<=hi);out[k]=(lo,hi)
    return out
def rows(freq):return [dict(target_masses=list(k),source_vector_count=n) for k,n in sorted(freq.items()) if n]
def audit(q):
    exact(q,('first','second'));req=[];receipts=[]
    for s in ('first','second'):
        lane=q[s];exact(lane,('request','receipt_sha256'))
        check(type(lane['receipt_sha256']) is str and re.fullmatch('[0-9a-f]{64}',lane['receipt_sha256']) is not None)
        r=lane['request'];exact(r,('common','common_sha256','projection_mapping','projection_receipt_sha256','conditions'));req.append(r)
    a,b=req
    check(canon(a['common'])==canon(b['common']) and a['common_sha256']==b['common_sha256'])
    check(canon(a['projection_mapping'])==canon(b['projection_mapping']) and a['projection_receipt_sha256']==b['projection_receipt_sha256'])
    check(canon(a['conditions'])!=canon(b['conditions']))
    for lane,r in zip(('first','second'),req):
        d=D.audit(r);check(digest(d)==q[lane]['receipt_sha256']);receipts.append(d)
    c=a['common'];src=vocab(c['source_vocab']);keys=sorted(src)
    limits={}
    for x in c['source_bounds']:
        exact(x,('category','lower','upper'));k=typed(x['category']);lo,hi=mass(x['lower']),mass(x['upper'])
        check(k in src and k not in limits and lo<=hi);limits[k]=(lo,hi)
    check(set(limits)==src);width=1
    for lo,hi in limits.values():width*=hi-lo+1;check(width<=256)
    orig=[]
    for label in ('before','after'):
        z=c[label];m,dst=mapping(z['mapping'],src);t={}
        for x in z['target_totals']:
            exact(x,('category','count'));k=typed(x['category']);check(k in dst and k not in t);t[k]=mass(x['count'])
        check(set(t)==set(dst));orig.append((m,dst,tuple(t[k] for k in dst)))
    m,dst=mapping(a['projection_mapping'],src);order=[tag(k) for k in dst]
    cond=[conds(r['conditions'],src) for r in req]
    freq=collections.defaultdict(collections.Counter);seen=0
    for v in itertools.product(*(range(limits[k][0],limits[k][1]+1) for k in keys)):
        seen+=1
        if not all(project(v,keys,m0,d0)==t for m0,d0,t in orig):continue
        x,y=[all(lo<=v[keys.index(k)]<=hi for k,(lo,hi) in z.items()) for z in cond]
        label='both' if x and y else 'first_only' if x else 'second_only' if y else 'neither'
        freq[project(v,keys,m,dst)][label]+=1
    check(seen==width)
    total={s:sum(v[s] for v in freq.values()) for s in STRATA}
    n=sum(total.values());first=total['first_only']+total['both'];second=total['second_only']+total['both']
    allfreq={k:sum(v.values()) for k,v in freq.items()}
    marg=[{k:v['first_only']+v['both'] for k,v in freq.items() if v['first_only']+v['both']},
          {k:v['second_only']+v['both'] for k,v in freq.items() if v['second_only']+v['both']}]
    # Actual D receipt equality across both unconditioned and independently
    # conditioned complete tuple marginals; no inference from coarse totals.
    for r,d,support,count in zip(req,receipts,marg,(first,second)):
        check(d['target_order']==order and d['common_sha256']==r['common_sha256'])
        check(d['projection_receipt_sha256']==r['projection_receipt_sha256'] and d['conditions_sha256']==digest(r['conditions']))
        check((d['candidate_vector_count'],d['common_feasible_vector_count'],d['conditioned_feasible_vector_count'])==(width,n,count))
        check(d['classification']==('globally_infeasible' if not n else 'condition_infeasible' if not count else 'feasible'))
        for label,expected in [('unconditioned',allfreq),('conditioned',support)]:
            z=d[label];check(z['joint_projected_totals']==rows(expected))
            check(z['source_vector_count']==sum(expected.values()) and z['distinct_projection_count']==len(expected))
    intersection=total['both'];union=first+second-intersection
    check(union==n-total['neither'])
    projected=set(marg[0])&set(marg[1]);shared={k for k,v in freq.items() if v['both']}
    check(shared<=projected)
    cls='globally_infeasible' if not n else 'both_empty' if not first and not second else 'first_empty' if not first else 'second_empty' if not second else 'disjoint' if not intersection else 'overlap'
    result=dict(schema='pocket.lattice.l08.condition_overlap.v1',
        scope='Exact overlap of two explicit hypothetical condition sets on the same common feasible vector space and prospective mapping. Aggregate target tuples and membership counts only, not inferred actual source values, inversion, or selected assignment.',
        input_sha256=digest(q),common_sha256=a['common_sha256'],projection_receipt_sha256=a['projection_receipt_sha256'],projection_mapping_sha256=digest(a['projection_mapping']),
        first_conditions_sha256=digest(a['conditions']),second_conditions_sha256=digest(b['conditions']),
        first_receipt_sha256=digest(receipts[0]),second_receipt_sha256=digest(receipts[1]),target_order=order,
        projection_version=a['projection_mapping']['selected_version'],candidate_vector_count=width,common_feasible_vector_count=n,
        classification=cls,condition_membership_counts=total,first_feasible_vector_count=first,second_feasible_vector_count=second,
        union_vector_count=union,intersection_vector_count=intersection,
        first_projected_tuple_count=len(marg[0]),second_projected_tuple_count=len(marg[1]),projected_tuple_overlap_count=len(projected),
        shared_latent_projected_tuple_count=len(shared),projected_overlap_without_shared_vector_count=len(projected-shared),
        target_tuple_overlap=[dict(target_masses=list(k),condition_membership_counts={s:v[s] for s in STRATA}) for k,v in sorted(freq.items())],
        actual_source_mass_inferred=False,automatic_assignment_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=D.C.B.parse(raw);r=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(r)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
