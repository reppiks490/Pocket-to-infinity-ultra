"""Exact joint feasibility of two declared many-to-one latent mass models."""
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
('portable_lattice/l08/reverse-mass-bounds/reverse_mass_bounds.py',7688,'0385bfdbf03aa3c24993423b1d0f323fda0a81c5553d96aee1ce79eafad622c7'),
('portable_lattice/l08/crosswalk.py',6323,'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'))
MAX_WIRE=524288
MAX_OUTPUT=262144
MAX_SOURCES=6
MAX_VECTORS=256
MAX_MASS=(1<<63)-1
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact common mass request."}}\n'
SIDES=('before','after')
KINDS={bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid common mass request')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def is_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def _load():
    saved=[]
    for rel,size,sha in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==sha);saved.append((p,b))
    # Preflight exact closure before activating reviewed B checked bytes; B
    # independently verifies and activates its own fixed literal root.
    p,b=saved[0];m=types.ModuleType('_lattice_l08_common_reviewed_reverse_bounds');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__)
    return m
try:B=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def typed(v):
    k=KINDS.get(type(v));check(k is not None)
    if type(v) is float:
        # Deliberately narrower than old root's real-zero normalization.
        check(math.isfinite(v) and not (v==0.0 and math.copysign(1.0,v)<0.0))
    if type(v) is int:check(v.bit_length()<=2048)
    if type(v) is str:check(len(v.encode('utf-8','strict'))<=512)
    return k,v
def tag(k):return dict(type=k[0],value=str(k[1]) if k[0]=='integer' else k[1])
def mass(v):check(type(v) is int and 0<=v<=MAX_MASS);return v
def vocab(v):
    check(type(v) is list and 1<=len(v)<=MAX_SOURCES)
    ks=[typed(x) for x in v];check(len(ks)==len(set(ks)));return set(ks)
def limits(raw,src):
    check(type(raw) is list and len(raw)==len(src));out={}
    for x in raw:
        exact(x,('category','lower','upper'));k=typed(x['category']);lo,hi=mass(x['lower']),mass(x['upper'])
        check(k in src and k not in out and lo<=hi);out[k]=(lo,hi)
    check(set(out)==src);return out
def version(s,src,raw_bounds):
    exact(s,('mapping','target_totals','receipt_sha256'));check(is_digest(s['receipt_sha256']))
    m=s['mapping'];exact(m,('source_vocab','target_vocab','selected_version','cardinality','edges'))
    check(vocab(m['source_vocab'])==src and m['cardinality']=='many_to_one')
    dst=vocab(m['target_vocab']);edges=m['edges']
    check(type(edges) is list and len(edges)==len(src));maps={}
    for e in edges:
        exact(e,('source','target','version'));a,b=typed(e['source']),typed(e['target'])
        check(a in src and a not in maps and b in dst and e['version']==m['selected_version']);maps[a]=b
    check(set(maps)==src and set(maps.values())==dst)
    raw=s['target_totals'];check(type(raw) is list and len(raw)==len(dst));totals={}
    for x in raw:
        exact(x,('category','count'));k=typed(x['category']);check(k in dst and k not in totals);totals[k]=mass(x['count'])
    check(set(totals)==dst)
    request=dict(mapping=m,target_totals=raw,source_bounds=raw_bounds)
    actual=B.audit(request);check(digest(actual)==s['receipt_sha256'])
    return maps,totals,actual
def attained(vectors,idx):
    return dict(min=min(v[idx] for v in vectors),max=max(v[idx] for v in vectors)) if vectors else None
def verify_receipt(keys,bounds,maps,totals,r,vectors):
    # Match actual B proof's independent feasibility and every source bound.
    check(r['globally_feasible']==bool(vectors) and r['source_count']==len(keys) and r['target_count']==len(totals) and r['total_target_mass']==sum(totals.values()))
    tags={canon(tag(k)):k for k in keys};targets={canon(tag(k)):k for k in totals}
    seen=set();seen_targets=set()
    for g in r['groups']:
        t=targets[canon(g['target'])];check(t not in seen_targets);seen_targets.add(t)
        members=[k for k in keys if maps[k]==t];check(g['target_total']==totals[t] and len(g['sources'])==len(members))
        lo=sum(bounds[k][0] for k in members);hi=sum(bounds[k][1] for k in members)
        check(g['sum_lower']==lo and g['sum_upper']==hi and g['group_feasible']==(lo<=totals[t]<=hi))
        for s in g['sources']:
            k=tags[canon(s['category'])];check(k in members and k not in seen);seen.add(k)
            check((s['declared_lower'],s['declared_upper'])==bounds[k])
            expected=attained(vectors,keys.index(k))
            if expected is None:check('feasible_lower' not in s and 'feasible_upper' not in s)
            else:check((s['feasible_lower'],s['feasible_upper'])==(expected['min'],expected['max']))
    check(seen==set(keys) and seen_targets==set(totals))
def audit(q):
    exact(q,('source_vocab','source_bounds','before','after'))
    src=vocab(q['source_vocab']);bounds=limits(q['source_bounds'],src);keys=sorted(src)
    n=1
    for lo,hi in bounds.values():
        n*=hi-lo+1;check(n<=MAX_VECTORS)
    raw_bounds=q['source_bounds']
    versions=[version(q[s],src,raw_bounds) for s in SIDES]
    check(versions[0][2]['selected_version']!=versions[1][2]['selected_version'])
    separate=[[],[]];common=[];seen=0
    # Independent exhaustive finite source vectors. All hypothetical values
    # are kept internal; only exact counts and attainable intervals emitted.
    for vector in itertools.product(*(range(bounds[k][0],bounds[k][1]+1) for k in keys)):
        seen+=1;matches=[]
        for i,(maps,totals,_) in enumerate(versions):
            projected=dict.fromkeys(totals,0)
            for k,x in zip(keys,vector):projected[maps[k]]+=x
            check(sum(projected.values())==sum(vector))
            ok=projected==totals;matches.append(ok)
            if ok:separate[i].append(vector)
        if all(matches):common.append(vector)
    check(seen==n and len(common)<=min(map(len,separate)))
    for (maps,totals,r),vv in zip(versions,separate):verify_receipt(keys,bounds,maps,totals,r,vv)
    result=dict(schema='pocket.lattice.l08.common_mass.v1',
        scope='Exact shared finite hypothetical source vectors under two explicit selected maps and supplied target totals. No inversion, selected assignment, measurement, probability or source truth. Negative real zero refused.',
        input_sha256=digest(q),source_vocab_sha256=digest([tag(k) for k in keys]),source_bounds_sha256=digest(raw_bounds),
        source_count=len(keys),candidate_vector_count=n,common_feasible_vector_count=len(common),classification='feasible' if common else 'infeasible',
        both_versions_individually_feasible=all(separate),
        versions={s:dict(receipt_sha256=digest(r),selected_version=r['selected_version'],mapping_audit_sha256=r['selected_mapping_audit_sha256'],
                         target_total_mass=r['total_target_mass'],feasible_vector_count=len(vv),individually_feasible=bool(vv)) for s,(_,__,r),vv in zip(SIDES,versions,separate)},
        source_bounds=[dict(category=tag(k),declared_lower=bounds[k][0],declared_upper=bounds[k][1],
                            before_attainable=attained(separate[0],i),after_attainable=attained(separate[1],i),common_attainable=attained(common,i)) for i,k in enumerate(keys)],
        actual_source_mass_inferred=False,automatic_assignment_performed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=B.parse(raw);result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
