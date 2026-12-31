"""Exact projected target totals of common hypothetical source mass vectors."""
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
('portable_lattice/l08/common-mass/common_mass.py',8339,'721b6ff4fb3832d0e6e8e8e6d3fba18dc77ace8814144a451e657000fc50451f'),
('portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py',7688,'0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7'),
('portable_lattice/l08/crosswalk.py',6323,'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact prospective mass request."}}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
MAX_SOURCES=6
MAX_VECTORS=256
MAX_CONDITIONS=2
MAX_MASS=(1<<63)-1
SIDES=('before','after')
KINDS={bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid prospective mass')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def is_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def _load():
    saved=[]
    for rel,size,sha in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==sha);saved.append((p,b))
    # All exact literal source bytes verified before same-byte C activation.
    # C and B repeat their own fixed verification before nested activation.
    p,b=saved[0];m=types.ModuleType('_lattice_l08_prospective_reviewed_common');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:C=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def typed(v):
    k=KINDS.get(type(v));check(k is not None)
    if type(v) is float:check(math.isfinite(v) and not (v==0.0 and math.copysign(1.0,v)<0.0))
    if type(v) is int:check(v.bit_length()<=2048)
    if type(v) is str:check(len(v.encode('utf-8','strict'))<=512)
    return k,v
def tag(k):return dict(type=k[0],value=str(k[1]) if k[0]=='integer' else k[1])
def mass(v):check(type(v) is int and 0<=v<=MAX_MASS);return v
def vocab(raw):
    check(type(raw) is list and 1<=len(raw)<=MAX_SOURCES);keys=[typed(x) for x in raw];check(len(keys)==len(set(keys)));return set(keys)
def model_mapping(raw,src):
    exact(raw,('source_vocab','target_vocab','selected_version','cardinality','edges'))
    check(vocab(raw['source_vocab'])==src and raw['cardinality']=='many_to_one')
    dst=vocab(raw['target_vocab']);edges=raw['edges'];check(type(edges) is list and len(edges)==len(src));maps={}
    for x in edges:
        exact(x,('source','target','version'));a,b=typed(x['source']),typed(x['target'])
        check(a in src and a not in maps and b in dst and x['version']==raw['selected_version']);maps[a]=b
    check(set(maps)==src and set(maps.values())==dst)
    return maps,dst
def conditions(raw,src):
    check(type(raw) is list and len(raw)<=MAX_CONDITIONS);out={}
    for x in raw:
        exact(x,('category','lower','upper'));k=typed(x['category']);lo,hi=mass(x['lower']),mass(x['upper'])
        check(k in src and k not in out and lo<=hi);out[k]=(lo,hi)
    return out
def attainable(vectors,i):
    return dict(min=min(v[i] for v in vectors),max=max(v[i] for v in vectors)) if vectors else None
def projection(v,keys,maps,dst):
    out=dict.fromkeys(dst,0)
    for k,n in zip(keys,v):out[maps[k]]+=n
    check(sum(out.values())==sum(v));return out
def report_projected(freq,targets):
    keys=sorted(freq);order=[tag(x) for x in targets];total=sum(freq.values())
    bounds=[]
    for i,k in enumerate(targets):
        if keys:
            lo=min(v[i] for v in keys);hi=max(v[i] for v in keys)
            low=next(v for v in keys if v[i]==lo);high=next(v for v in keys if v[i]==hi)
            # These witnesses identify projected target tuples only, not
            # latent source vectors or a chosen source distribution.
            b=dict(attainable=dict(min=lo,max=hi),min_projection_sha256=digest(dict(target_order=order,target_masses=list(low))),
                   max_projection_sha256=digest(dict(target_order=order,target_masses=list(high))))
        else:b=dict(attainable=None,min_projection_sha256=None,max_projection_sha256=None)
        bounds.append(dict(category=tag(k),**b))
    return dict(source_vector_count=total,distinct_projection_count=len(keys),target_bounds=bounds,
                joint_projected_totals=[dict(target_masses=list(v),source_vector_count=freq[v]) for v in keys])
def audit(q):
    exact(q,('common','common_sha256','projection_mapping','projection_receipt_sha256','conditions'))
    check(is_digest(q['common_sha256']) and is_digest(q['projection_receipt_sha256']))
    c=q['common']
    # Exact actual C recomputes both original B receipts under shared bounds.
    prior=C.audit(c);check(digest(prior)==q['common_sha256'])
    src=vocab(c['source_vocab']);keys=sorted(src);bounds={}
    for x in c['source_bounds']:
        exact(x,('category','lower','upper'));k=typed(x['category']);lo,hi=mass(x['lower']),mass(x['upper'])
        check(k in src and k not in bounds and lo<=hi);bounds[k]=(lo,hi)
    check(set(bounds)==src)
    width=1
    for lo,hi in bounds.values():width*=hi-lo+1;check(width<=MAX_VECTORS)
    initial=[]
    for side in SIDES:
        s=c[side];maps,dst=model_mapping(s['mapping'],src);totals={}
        for x in s['target_totals']:
            exact(x,('category','count'));k=typed(x['category']);check(k in dst and k not in totals);totals[k]=mass(x['count'])
        check(set(totals)==dst);initial.append((maps,sorted(dst),totals))
    p=q['projection_mapping'];third,targets=model_mapping(p,src);targets=sorted(targets)
    check(p['selected_version'] not in {c[s]['mapping']['selected_version'] for s in SIDES})
    # Actual reviewed root independently verifies the explicit third map.
    root=C.B._pinned_dependency(check_disk=True);r=root.audit(p)
    check(r['valid'] and r['selected_version_present'] and digest(r)==q['projection_receipt_sha256'])
    cond=conditions(q['conditions'],src)
    separate=[[],[]];common=[];conditioned=0;unfreq=collections.Counter();confreq=collections.Counter();seen=0
    for v in itertools.product(*(range(bounds[k][0],bounds[k][1]+1) for k in keys)):
        seen+=1;matches=[]
        for i,(maps,dst,totals) in enumerate(initial):
            ok=projection(v,keys,maps,dst)==totals;matches.append(ok)
            if ok:separate[i].append(v)
        if not all(matches):continue
        common.append(v)
        projected=projection(v,keys,third,targets);tv=tuple(projected[t] for t in targets);unfreq[tv]+=1
        if all(lo<=v[keys.index(k)]<=hi for k,(lo,hi) in cond.items()):
            confreq[tv]+=1;conditioned+=1
    # Independently reconcile all C original separate/common counts/extrema.
    check(seen==width==prior['candidate_vector_count'] and len(common)==prior['common_feasible_vector_count'])
    check(prior['classification']==('feasible' if common else 'infeasible'))
    for s,vv in zip(SIDES,separate):check(len(vv)==prior['versions'][s]['feasible_vector_count'])
    profiles={canon(x['category']):x for x in prior['source_bounds']};check(len(profiles)==len(keys))
    for i,k in enumerate(keys):
        p0=profiles[canon(tag(k))]
        check((p0['declared_lower'],p0['declared_upper'])==bounds[k])
        for label,vv in [('before',separate[0]),('after',separate[1]),('common',common)]:
            check(p0[label+'_attainable']==attainable(vv,i))
    check(sum(unfreq.values())==len(common) and sum(confreq.values())==conditioned<=len(common))
    check(all(v in unfreq and n<=unfreq[v] for v,n in confreq.items()))
    result=dict(schema='pocket.lattice.l08.prospective_mass.v1',
        scope='Exact hypothetical third-map target projections of common source vectors, optionally restricted by explicit source conditions. No inferred source distribution, inversion, probability or selected assignment.',
        input_sha256=digest(q),common_sha256=digest(prior),projection_receipt_sha256=digest(r),projection_mapping_sha256=digest(q['projection_mapping']),conditions_sha256=digest(q['conditions']),
        projection_version=p['selected_version'],source_count=len(keys),target_count=len(targets),condition_count=len(cond),target_order=[tag(k) for k in targets],
        candidate_vector_count=width,common_feasible_vector_count=len(common),conditioned_feasible_vector_count=conditioned,
        classification='globally_infeasible' if not common else 'condition_infeasible' if not conditioned else 'feasible',
        unconditioned=report_projected(unfreq,targets),conditioned=report_projected(confreq,targets),
        actual_source_mass_inferred=False,automatic_assignment_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=C.B.parse(raw);r=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(r)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
