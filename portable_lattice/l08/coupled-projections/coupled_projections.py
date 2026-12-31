"""Joint prospective-map target projections of a shared finite latent set."""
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
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected exact bounded paired prospective projection request."}}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
KINDS={bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid coupled projections')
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
    p,b=held[0];m=types.ModuleType('_lattice_l08_e_reviewed_prospective');m.__file__=str(p)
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
def marginals(freq):
    first=collections.Counter();second=collections.Counter()
    for (a,b),n in freq.items():first[a]+=n;second[b]+=n
    return first,second
def rows(freq):return [dict(target_masses=list(k),source_vector_count=n) for k,n in sorted(freq.items())]
def describe(freq):
    a,b=marginals(freq);count=sum(freq.values());potential=len(a)*len(b)
    check(sum(a.values())==sum(b.values())==count and len(freq)<=potential)
    return dict(source_vector_count=count,first_distinct_projection_count=len(a),second_distinct_projection_count=len(b),
        cartesian_candidate_pair_count=potential,jointly_attainable_pair_count=len(freq),cartesian_unattainable_pair_count=potential-len(freq),
        cartesian_product_fully_attainable=potential==len(freq) if count else None,
        first_marginal=rows(a),second_marginal=rows(b),
        joint_projection_totals=[dict(first_target_masses=list(x),second_target_masses=list(y),source_vector_count=n) for (x,y),n in sorted(freq.items())])
def audit(q):
    exact(q,('first','second'));req=[];receipts=[]
    for label in ('first','second'):
        side=q[label];exact(side,('request','receipt_sha256'))
        check(type(side['receipt_sha256']) is str and re.fullmatch('[0-9a-f]{64}',side['receipt_sha256']) is not None)
        r=side['request'];exact(r,('common','common_sha256','projection_mapping','projection_receipt_sha256','conditions'));req.append(r)
    a,b=req
    # Refuse independently valid but incompatible D requests. Byte-domain
    # equality is intentionally narrower than inferred semantic equivalence.
    check(canon(a['common'])==canon(b['common']) and a['common_sha256']==b['common_sha256'])
    check(canon(a['conditions'])==canon(b['conditions']))
    check(a['projection_mapping']['selected_version']!=b['projection_mapping']['selected_version'])
    for label,r in zip(('first','second'),req):
        d=D.audit(r);check(digest(d)==q[label]['receipt_sha256']);receipts.append(d)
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
    projected=[mapping(r['projection_mapping'],src) for r in req]
    for (_,dst),r,d in zip(projected,req,receipts):
        check(d['target_order']==[tag(k) for k in dst] and d['common_sha256']==r['common_sha256'])
    cond={}
    for z in a['conditions']:
        exact(z,('category','lower','upper'));k=typed(z['category']);lo,hi=mass(z['lower']),mass(z['upper'])
        check(k in src and k not in cond and lo<=hi);cond[k]=(lo,hi)
    check(len(cond)<=2)
    full=collections.Counter();subset=collections.Counter();seen=0
    for v in itertools.product(*(range(limits[k][0],limits[k][1]+1) for k in keys)):
        seen+=1
        if not all(project(v,keys,m,dst)==t for m,dst,t in orig):continue
        pair=tuple(project(v,keys,m,dst) for m,dst in projected);full[pair]+=1
        if all(lo<=v[keys.index(k)]<=hi for k,(lo,hi) in cond.items()):subset[pair]+=1
    n=sum(full.values());k=sum(subset.values())
    check(seen==width and all(v<=full[p] for p,v in subset.items()))
    cls='globally_infeasible' if not n else 'condition_infeasible' if not k else 'feasible'
    for d in receipts:
        check((d['candidate_vector_count'],d['common_feasible_vector_count'],d['conditioned_feasible_vector_count'],d['classification'])==(width,n,k,cls))
    # Exact agreement of BOTH independent D marginal tuple distributions,
    # not just matching counts or matching extrema.
    for label,freq in [('unconditioned',full),('conditioned',subset)]:
        for m,d in zip(marginals(freq),receipts):
            r=d[label]
            check(r['joint_projected_totals']==rows(m))
            check(r['source_vector_count']==sum(m.values()) and r['distinct_projection_count']==len(m))
    result=dict(schema='pocket.lattice.l08.coupled_projections.v1',
        scope='Exact joint prospective target projection tuples of the same finite hypothetical common source vectors. Counts of hypothetical vectors, not probabilities. No source vector, inferred distribution, inversion or selected assignment.',
        input_sha256=digest(q),common_sha256=a['common_sha256'],conditions_sha256=digest(a['conditions']),
        first_receipt_sha256=digest(receipts[0]),second_receipt_sha256=digest(receipts[1]),
        first_mapping_sha256=digest(a['projection_mapping']),second_mapping_sha256=digest(b['projection_mapping']),
        first_target_order=[tag(k) for k in projected[0][1]],second_target_order=[tag(k) for k in projected[1][1]],
        first_projection_version=a['projection_mapping']['selected_version'],second_projection_version=b['projection_mapping']['selected_version'],
        candidate_vector_count=width,common_feasible_vector_count=n,conditioned_feasible_vector_count=k,classification=cls,
        unconditioned=describe(full),conditioned=describe(subset),actual_source_mass_inferred=False,automatic_assignment_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=D.C.B.parse(raw);r=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(r)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
