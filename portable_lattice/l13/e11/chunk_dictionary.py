"""E11 exact declared chunk merge to observed-count dictionary delta."""
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
PINS={
 'portable_lattice/l01/chunks/schema_chunks.py':('4fd7bdf641bca135d95235c4807465bbf8b4789409f3fd7b265084d0fb98d2f7',7895),
 'portable_lattice/l01/schema_drift.py':('ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9',6188),
 'portable_lattice/l13/delta/dictionary_delta.py':('f9cfa2af47757e7c948df995c4adeca5fcfdc1ca108fe395ad5e6d5e386aea52',7955),
 'portable_lattice/l13/dictionary_renderer.py':('1abcb9bf5e62c6db9bf69426bf829c345b518c9e519e9ffcf81af0a8c960ab2c',6759),
}
MAX_INPUT_BYTES=2*1024*1024
MAX_SIDE_BYTES=262144
MAX_DELTA_BYTES=524288
MAX_OUTPUT_BYTES=8*1024*1024
MAX_FIELDS=128
MAX_CHUNKS=32
ENVELOPE={'expected_chunk_ids','receipts','before_fields','after_fields'}
FIELD_KEYS={'name','type','description','required'}
EMPTY='uncomparable_empty_snapshot'
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def require(ok):
    if not ok:raise RuntimeError('integration invariant failed')
def _equal(a,b):return canonical(a)==canonical(b)
def _budget(v,limit):
    n=0
    for piece in json.JSONEncoder(sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).iterencode(v):
        n+=len(piece)
        if n>limit:raise ValueError('canonical byte bound')
def verify_pins():
    for n,(h,size) in PINS.items():
        p=ROOT/n
        if p.is_symlink() or p.resolve()!=p or not p.is_file() or p.stat().st_size!=size or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
            raise RuntimeError('reviewed source pin mismatch')
def _text(v,bound,nonempty=False):
    if type(v) is not str or len(v)>bound or (nonempty and not v.strip()):
        raise ValueError('invalid dictionary text')
    if any(unicodedata.category(c) in ('Cc','Cf','Cs','Zl','Zp') for c in v):
        raise ValueError('nonportable dictionary text')
    try:raw=v.encode('utf-8','strict')
    except UnicodeError:raise ValueError('invalid Unicode') from None
    if len(raw)>bound:raise ValueError('dictionary text bound')

def _metadata(fields):
    # The exact original renderer does not represent an entirely empty dictionary.
    if type(fields) is not list or not 1<=len(fields)<=MAX_FIELDS:raise ValueError('each declaration list must be nonempty and bounded')
    result={}
    for f in fields:
        if type(f) is not dict or not FIELD_KEYS<=set(f)<=FIELD_KEYS|{'unit'}:
            raise ValueError('invalid declaration')
        _text(f['name'],128,True);_text(f['type'],128,True);_text(f['description'],4096,True)
        if 'unit' in f:_text(f['unit'],128)
        if type(f['required']) is not bool or f['name'] in result:raise ValueError('duplicate or invalid declaration')
        result[f['name']]=dict(f)
    return result

def _merge(ids,receipts):
    from portable_lattice.l01.chunks.schema_chunks import merge
    return merge(ids,receipts)

def _delta(before,after):
    from portable_lattice.l13.delta.dictionary_delta import render
    return render(before,after)

def _renderer(obj):
    from portable_lattice.l13.dictionary_renderer import render
    return render(**obj)

def _rate(l,ln,r,rn):
    if not ln or not rn:return EMPTY
    x,y=Fraction(l,ln),Fraction(r,rn)
    return 'increased' if y>x else 'decreased' if y<x else 'unchanged'

def _verify_merge(ids,receipts,r):
    # Recompute sufficient statistics from every validated receipt without relying
    # on a merged field's absent count; missing chunks contribute all absent.
    n={side:sum(x['rows_'+side] for x in receipts) for side in ('before','after')}
    accum={}
    for receipt in receipts:
        for f in receipt['fields']:
            by_side=accum.setdefault(f['field'],{'before':Counter(),'after':Counter()})
            for side in ('before','after'):
                # Counter accumulates explicit nulls and typed nonnull counts.
                by_side[side]['null']+=f[side]['null']
                by_side[side].update(f[side]['types'])
    independent=[]
    for name in sorted(accum):
        sides={}
        for side in ('before','after'):
            c=accum[name][side];present=sum(c.values())
            sides[side]={'present':present,'absent':n[side]-present,'null':c['null'],
                'types':{k:v for k,v in c.items() if k!='null' and v},'required_observed':present==n[side] if n[side] else None}
        l,a=sides['before'],sides['after'];comparable=bool(n['before'] and n['after'])
        presence=EMPTY if not comparable else 'introduced' if not l['present'] else 'removed' if not a['present'] else 'observed_on_both_sides'
        independent.append({'field':name,**sides,'presence_change':presence,
            'types_added':sorted(set(a['types'])-set(l['types'])) if comparable else [],
            'types_removed':sorted(set(l['types'])-set(a['types'])) if comparable else [],
            'absent_rate_change':_rate(l['absent'],n['before'],a['absent'],n['after']),
            'null_rate_change':_rate(l['null'],n['before'],a['null'],n['after'])})
    expected={'schema':'pocket.lattice.l01.observed_schema_drift.v1','observation_only':True,
        'rows_before':n['before'],'rows_after':n['after'],'comparison_available':bool(n['before'] and n['after']),'fields':independent}
    require(_equal(r['result'],expected) and r['result_sha256']==digest(expected))
    require(r['schema']=='pocket.lattice.l01-b.merged.v1' and r['rows_before']==n['before'] and r['rows_after']==n['after'])
    inventory=sorted([{k:x[k] for k in ('chunk_id','input_sha256','receipt_sha256')} for x in receipts],key=lambda x:x['chunk_id'])
    require(r['declared_chunk_ids']==sorted(ids) and _equal(r['source_receipts'],inventory))
    for k in ('declared_receipt_inventory_verified','receipt_count_conservation_verified'):require(r[k] is True)
    for k in ('disjointness_verified','source_completeness_verified','receipt_authenticity_verified'):require(r[k] is False)
    return n,{x['field']:x for x in independent}

def _projection(meta,profiles,side,n):
    # "Observed" includes explicit null presence for declaration matching.
    seen={k for k,v in profiles.items() if v[side]['present']>0}
    if not seen<=set(meta):raise ValueError('observed field lacks side declaration')
    columns=[];evidence=[]
    for name in sorted(meta):
        p=profiles[name][side] if name in profiles else {'present':0,'absent':n,'null':0,'types':{}}
        absent,nul,nonnull=p['absent'],p['null'],sum(p['types'].values())
        require(absent+nul+nonnull==n and nul+nonnull==p['present'])
        entry={'column':name,'denominator':n,'absent':absent,'null':nul,'observed':nonnull,'unobserved':absent+nul}
        state='no_rows' if n==0 else 'observed_in_supplied_rows' if p['present'] else 'all_absent_in_supplied_rows'
        columns.append(entry)
        evidence.append({**entry,'observation_state':state})
    obj={'fields':[meta[x] for x in sorted(meta)],'column_counts':columns}
    _budget(obj,MAX_SIDE_BYTES)
    return obj,evidence

def _metadata_norm(meta):
    return {'type':meta['type'],'unit':{'declared':'unit' in meta,'value':meta.get('unit','')},
        'description':meta['description'],'required':meta['required']}
def _metric(column,key):
    if column is None:return {'availability':'field_unavailable','count':None,'denominator':None,'fraction':None}
    n=column['denominator'];count=column[key];f=Fraction(count,n) if n else None
    return {'availability':'available' if n else 'no_rows','count':count,'denominator':n,
        'fraction':{'numerator':f.numerator,'denominator':f.denominator} if f is not None else None}
def _direction(x,y):
    if x['fraction'] is None or y['fraction'] is None:return 'unavailable'
    a,b=[Fraction(v['fraction']['numerator'],v['fraction']['denominator']) for v in (x,y)]
    return 'increased' if b>a else 'decreased' if b<a else 'unchanged'

def _verify_delta(before,after,delta,n):
    # Independently reconstruct declaration metadata and all denominator/fraction
    # classifications; compare the entire structured field projection.
    maps=[]
    for obj in (before,after):
        maps.append(({f['name']:_metadata_norm(f) for f in obj['fields']},{c['column']:c for c in obj['column_counts']}))
    (bm,bc),(am,ac)=maps
    counts={'common':0,'introduced':0,'removed':0};expected=[]
    for field in sorted(set(bm)|set(am)):
        l,r=bm.get(field),am.get(field);b,a=bc.get(field),ac.get(field)
        status='introduced' if l is None else 'removed' if r is None else 'common'
        counts[status]+=1
        changes=[k for k in ('type','unit','description','required') if l[k]!=r[k]] if status=='common' else []
        metrics={}
        for label,key in (('absent','absent'),('null','null'),('nonnull','observed')):
            x,y=_metric(b,key),_metric(a,key)
            metrics[label]={'before':x,'after':y,'direction':_direction(x,y)}
        expected.append({'field':field,'status':status,'declared_before':l,'declared_after':r,'declared_changed_fields':changes,
            'observed_required_before':b['absent']==0 if b is not None and b['denominator'] else None,
            'observed_required_after':a['absent']==0 if a is not None and a['denominator'] else None,'observed_metrics':metrics})
    require(_equal(delta['fields'],expected) and _equal(delta['counts'],counts))
    require(delta['before_denominator']==n['before'] and delta['after_denominator']==n['after'])
    require(delta['schema']=='pocket.lattice.l13-b.accessible_dictionary_delta.v1' and delta['scope']=='supplied_dictionary_snapshots_only')
    for key in ('migration_authorized','declared_type_validity_verified','source_completeness_verified'):require(delta[key] is False)
    for key in ('html','text'):
        require(type(delta[key]) is str and delta[key+'_sha256']==hashlib.sha256(delta[key].encode('utf-8')).hexdigest())
    # Re-run exact pinned static renderer on each exact verified input, check
    # actual renderer digests and every input count before publishing the delta.
    hashes={}
    for side,obj in (('before',before),('after',after)):
        rendered=_renderer(obj);h=digest(rendered)
        require(delta['validated_'+side+'_renderer_sha256']==h)
        require(rendered['denominator']==n[side] and rendered['count_conservation_verified'] is True)
        require(len(rendered['rows'])==len(obj['column_counts']))
        for row,c in zip(rendered['rows'],obj['column_counts']):
            require(row['name']==c['column'] and all(row[k]==c[k] for k in ('denominator','absent','null','observed')))
        hashes[side]=h
    return hashes

def report(spec):
    verify_pins()
    if type(spec) is not dict or set(spec)!=ENVELOPE:raise ValueError('invalid input envelope')
    ids,receipts=spec['expected_chunk_ids'],spec['receipts']
    if type(ids) is not list or not 1<=len(ids)<=MAX_CHUNKS or type(receipts) is not list or len(receipts)>MAX_CHUNKS:
        raise ValueError('invalid bounded chunk inventory')
    before_meta,after_meta=_metadata(spec['before_fields']),_metadata(spec['after_fields'])
    _budget(spec,MAX_INPUT_BYTES);input_hash=digest(spec)
    merge_input={'expected_chunk_ids':ids,'receipts':receipts};merge_input_hash=digest(merge_input)
    merged=_merge(ids,receipts)
    require(digest(spec)==input_hash)
    try:n,profiles=_verify_merge(ids,receipts,merged)
    except (KeyError,TypeError,ValueError) as exc:raise RuntimeError('invalid merged receipt') from None
    before,bproj=_projection(before_meta,profiles,'before',n['before'])
    after,aproj=_projection(after_meta,profiles,'after',n['after'])
    delta_input={'before':before,'after':after};_budget(delta_input,MAX_DELTA_BYTES);delta_input_hash=digest(delta_input)
    delta=_delta(before,after)
    require(digest(spec)==input_hash and digest(delta_input)==delta_input_hash)
    try:renderer_hashes=_verify_delta(before,after,delta,n)
    except (KeyError,TypeError,ValueError) as exc:raise RuntimeError('invalid dictionary delta receipt') from None
    require(digest(delta_input)==delta_input_hash)
    result={'schema':'pocket.lattice.e11.chunk_receipt_dictionary_delta.v1','observation_only':True,'source_completeness_verified':False,
        'disjointness_verified':False,'receipt_authenticity_verified':False,'declared_type_validity_verified':False,'migration_authorized':False,
        'counts':{'chunks':len(ids),'rows_before':n['before'],'rows_after':n['after'],'before_declared_fields':len(before_meta),'after_declared_fields':len(after_meta),
          'before_observed_fields':sum(x['observation_state']=='observed_in_supplied_rows' for x in bproj),
          'after_observed_fields':sum(x['observation_state']=='observed_in_supplied_rows' for x in aproj)},
        'inventory':{'declared_chunk_ids':merged['declared_chunk_ids'],'source_receipts':merged['source_receipts'],
            'declared_receipt_inventory_verified':True,'receipt_count_conservation_verified':True},
        'projection':{'before':bproj,'after':aproj},'dictionary_delta':delta,
        'source_pins':{k:v[0] for k,v in PINS.items()},
        'receipts':{'input_sha256':input_hash,'merge_input_sha256':merge_input_hash,'merge_output_sha256':digest(merged),
            'merged_result_sha256':merged['result_sha256'],'before_projected_input_sha256':digest(before),'after_projected_input_sha256':digest(after),
            'dictionary_delta_input_sha256':delta_input_hash,'dictionary_delta_output_sha256':digest(delta),
            'before_renderer_sha256':renderer_hashes['before'],'after_renderer_sha256':renderer_hashes['after']}}
    _budget(result,MAX_OUTPUT_BYTES)
    return result

def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def _int(s):
    if len(s)>17:raise ValueError('integer token bound')
    return int(s)
def _other(_):raise ValueError('unexpected numeric value')
def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_INPUT_BYTES:raise ValueError('raw input byte bound')
    return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=_unique,parse_int=_int,parse_float=_other,parse_constant=_other)
def main():
    try:payload=canonical(report(decode(sys.stdin.buffer.read(MAX_INPUT_BYTES+1))))
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        sys.stderr.buffer.write(b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded consistent chunk receipts and explicit per-side dictionary declarations."}}\n');return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned dependency or integration invariant failed."}}\n');return 2
    sys.stdout.buffer.write(payload+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
