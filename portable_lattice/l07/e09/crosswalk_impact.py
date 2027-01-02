"""E09 fixed two-stage typed crosswalk projection and unchanged-child FK impact."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
PINS={
 'portable_lattice/l08/compose/crosswalk_compose.py':('2d3920e9b557a547a53348434b39a7371322d6618d311f3e73c4402c8d926925',9255),
 'portable_lattice/l08/crosswalk.py':('c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee',6323),
 'portable_lattice/l07/impact/impact_audit.py':('364178b84fddee41584208f270b2ee88ccd272fb569ffc7ca5d12ec2f9983306',4535),
 'portable_lattice/l07/foreign_key_audit.py':('38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17',5004),
}
MAX_INPUT_BYTES=1_048_576
MAX_OUTPUT_BYTES=2_097_152
MAX_ROWS=1000
MAX_FIELDS=64
MAX_CATEGORIES=256
MAX_EDGES=2048
MAX_SAFE_INT=2**53-1
STATES=('valid','ambiguous','orphan','absent','null')
TYPES={bool:'boolean',int:'integer',float:'real',str:'string'}
ENVELOPE={'a_to_b','b_to_c','children','source_field','target_field','parents_before','parents_after'}
STAGE={'source_vocab','target_vocab','selected_version','cardinality','edges'}
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def _budget(v,limit):
    size=0
    encoder=json.JSONEncoder(sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))
    for piece in encoder.iterencode(v):
        size+=len(piece)
        if size>limit:raise ValueError('canonical byte bound exceeded')
def require(ok):
    if not ok:raise RuntimeError('integration invariant failed')
def verify_pins():
    for n,(h,b) in PINS.items():
        p=ROOT/n
        if p.is_symlink() or p.resolve()!=p or not p.is_file() or p.stat().st_size!=b or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
            raise RuntimeError('reviewed source pin mismatch')

def _text(s,bound,nonblank=False,byte_bound=False):
    if type(s) is not str or len(s)>bound or (nonblank and not s.strip()):
        raise ValueError('invalid bounded text')
    try:raw=s.encode('utf-8','strict')
    except UnicodeError:raise ValueError('invalid Unicode') from None
    if byte_bound and len(raw)>bound:raise ValueError('text byte limit')
    return s

def _scalar(v,category=False):
    t=type(v)
    if v is None and not category:return
    if t not in TYPES:raise ValueError('unsupported scalar')
    if t is int and abs(v)>MAX_SAFE_INT:raise ValueError('integer shared-domain limit')
    # The reviewed crosswalk normalizes signed binary64 zero, while FK
    # serializes exact float.hex identity. Refuse both signs at this boundary.
    if t is float and (not math.isfinite(v) or v==0.0):raise ValueError('real shared-domain limit')
    if t is str:_text(v,512 if category else 4096,byte_bound=category)

def _key(v):
    _scalar(v,category=True)
    return TYPES[type(v)],v.hex() if type(v) is float else v

def _wrapped(v):return {'type':TYPES[type(v)],'value':v}
def _unwrapped(w):
    require(type(w) is dict and set(w)=={'type','value'})
    try:k=_key(w['value'])
    except ValueError:raise RuntimeError('invalid typed witness') from None
    require(w['type']==k[0]);return k

def _validate_stage(s):
    if type(s) is not dict or set(s)!=STAGE:raise ValueError('invalid crosswalk stage')
    _text(s['selected_version'],512,nonblank=True,byte_bound=True)
    if type(s['cardinality']) is not str or s['cardinality'] not in ('one_to_one','many_to_one'):
        raise ValueError('invalid cardinality')
    for n in ('source_vocab','target_vocab'):
        v=s[n]
        if type(v) is not list or not 1<=len(v)<=MAX_CATEGORIES:raise ValueError('invalid vocabulary')
        for item in v:_scalar(item,category=True)
    if type(s['edges']) is not list or len(s['edges'])>MAX_EDGES:raise ValueError('invalid edge count')
    for e in s['edges']:
        if type(e) is not dict or set(e)!={'source','target','version'}:raise ValueError('invalid edge')
        _scalar(e['source'],category=True);_scalar(e['target'],category=True)
        _text(e['version'],512,nonblank=True,byte_bound=True)

def _rows(rows,limit):
    if type(rows) is not list or len(rows)>MAX_ROWS:raise ValueError('row count limit')
    for row in rows:
        if type(row) is not dict or len(row)>limit:raise ValueError('invalid bounded flat record')
        for k,v in row.items():_text(k,256);_scalar(v)

def _compose(a,b):
    from portable_lattice.l08.compose.crosswalk_compose import compose
    return compose(a,b)

def _impact(spec):
    from portable_lattice.l07.impact.impact_audit import audit
    return audit(spec)

def _selected(s):
    # This independent reconstruction executes only after pinned validation.
    pairs={}
    for e in s['edges']:
        if e['version']!=s['selected_version']:continue
        k=_key(e['source'])
        require(k not in pairs)
        pairs[k]=e['target']
    require(set(pairs)=={_key(x) for x in s['source_vocab']})
    return pairs

def _witnesses(a,b,r):
    m1,m2=_selected(a),_selected(b)
    require({_key(x) for x in a['target_vocab']}==set(m2))
    require(r['middle_vocab_exact_typed_match'] is True and r['observation_only'] is True)
    for n,s in (('a_to_b',a),('b_to_c',b)):
        audit=r['stage_audits'][n]
        require(audit['valid'] is True and audit['selected_version_present'] is True and audit['selected_version']==s['selected_version'])
    observed={}
    for w in r['witnesses']:
        require(type(w) is dict and set(w)=={'source','middle','target'})
        x,m,t=(_unwrapped(w[n]) for n in ('source','middle','target'))
        require(x in m1 and x not in observed and m==_key(m1[x]) and m in m2 and t==_key(m2[m]))
        observed[x]=w
    require(set(observed)==set(m1))
    final={}
    for w in r['final_mappings']:
        require(type(w) is dict and set(w)=={'source','target'})
        x,t=_unwrapped(w['source']),_unwrapped(w['target'])
        require(x in observed and x not in final and t==_unwrapped(observed[x]['target']))
        final[x]=t
    require(set(final)==set(observed))
    counts=r['counts']
    require(counts=={'a_categories':len(m1),'b_categories':len(m2),'c_categories':len({_key(x) for x in b['target_vocab']}),
                     'witnesses':len(observed),'final_mappings':len(final)})
    return observed

def _states(parents,projected,target):
    counts=Counter(_key(r[target]) for r in parents)
    statuses=[]
    for row in projected:
        n=counts[_key(row[target])]
        statuses.append('orphan' if n==0 else 'valid' if n==1 else 'ambiguous')
    parents_partition={'input':len(parents),'unique':sum(n for n in counts.values() if n==1),
                       'duplicate':sum(n for n in counts.values() if n>1),'absent':0,'null':0}
    return statuses,parents_partition

def _validate_impact(spec,r):
    independent={}
    for label in ('before','after'):
        states,parents_count=_states(spec['parents_'+label],spec['children'],spec['parent_keys'][0])
        independent[label]=states
        part=r[label]['receipt']
        require(r[label]['sha256']==digest(part) and part['parent_keys']==spec['parent_keys'] and part['child_keys']==spec['child_keys'])
        require(part['counts']['parents']==parents_count)
        require(part['counts']['children']=={'input':len(states),**{s:states.count(s) for s in STATES}})
        require(len(part['children'])==len(states))
        for i,(x,s) in enumerate(zip(part['children'],states)):require(x['index']==i and x['status']==s)
    require(r['input_sha256']=={k:digest(spec[k]) for k in sorted(spec)})
    indices={s:{t:[] for t in STATES} for s in STATES}
    for i,(s,t) in enumerate(zip(independent['before'],independent['after'])):indices[s][t].append(i)
    matrix={s:{t:len(v) for t,v in m.items()} for s,m in indices.items()}
    changed=[i for i,(s,t) in enumerate(zip(independent['before'],independent['after'])) if s!=t]
    counts={'children':len(spec['children']),'changed':len(changed),'unchanged':len(spec['children'])-len(changed)}
    require(r['matrix']==matrix and r['indices']==indices and r['changed_indices']==changed and r['counts']==counts)
    return matrix,indices,changed,counts

def report(spec):
    """Explicit valid typed path projection and fixed parent-impact comparison; no source mutation."""
    verify_pins()
    if type(spec) is not dict or set(spec)!=ENVELOPE:raise ValueError('invalid input envelope')
    a,b=spec['a_to_b'],spec['b_to_c']
    _validate_stage(a);_validate_stage(b)
    source=_text(spec['source_field'],256,nonblank=True);target=_text(spec['target_field'],256,nonblank=True)
    if source==target:raise ValueError('source and target field must differ')
    children,before,after=spec['children'],spec['parents_before'],spec['parents_after']
    _rows(children,MAX_FIELDS-1);_rows(before,MAX_FIELDS);_rows(after,MAX_FIELDS)
    _budget(spec,MAX_INPUT_BYTES)
    input_hash=digest(spec)
    ak={_key(x) for x in a['source_vocab']};ck={_key(x) for x in b['target_vocab']}
    for row in children:
        if source not in row or target in row or row[source] is None or _key(row[source]) not in ak:
            raise ValueError('unmapped or missing category or target collision')
    for row in before+after:
        if target not in row or row[target] is None or _key(row[target]) not in ck:
            raise ValueError('invalid explicit parent target category')
    original_children_hash=digest(children)
    composition=_compose(a,b)
    require(digest(spec)==input_hash)
    try:witnesses=_witnesses(a,b,composition)
    except (KeyError,TypeError,ValueError) as exc:raise RuntimeError('invalid composition receipt') from None
    projected=[];child_witnesses=[]
    for i,row in enumerate(children):
        w=witnesses[_key(row[source])]
        new=dict(row);new[target]=w['target']['value'];projected.append(new)
        child_witnesses.append({'index':i,'source_type':w['source']['type'],'middle_type':w['middle']['type'],
                                'target_type':w['target']['type'],'path_sha256':digest(w)})
    require(digest(children)==original_children_hash)
    require(all(set(p)==set(c)|{target} and digest({k:p[k] for k in c})==digest(c) for c,p in zip(children,projected)))
    _budget(projected,MAX_OUTPUT_BYTES)
    impact_input={'parents_before':before,'parents_after':after,'children':projected,'parent_keys':[target],'child_keys':[target]}
    _budget(impact_input,4*1024*1024)
    impact_input_hash=digest(impact_input)
    impact=_impact(impact_input)
    require(digest(impact_input)==impact_input_hash and digest(children)==original_children_hash and digest(spec)==input_hash)
    try:matrix,indices,changed,counts=_validate_impact(impact_input,impact)
    except (KeyError,TypeError,ValueError) as exc:raise RuntimeError('invalid impact receipt') from None
    out={'schema':'pocket.lattice.e09.two_stage_crosswalk_fk_impact.v1','observation_only':True,
         'source_data_mutated':False,'parent_payload_joined':False,'source_completeness_verified':False,'entity_identity_inferred':False,
         'counts':counts,'matrix':matrix,'indices':indices,'changed_indices':changed,
         'parents_before_counts':impact['before']['receipt']['counts']['parents'],
         'parents_after_counts':impact['after']['receipt']['counts']['parents'],
         'crosswalk_counts':composition['counts'],'selected_path_hashes':sorted(digest(w) for w in witnesses.values()),
         'child_witnesses':child_witnesses,'source_pins':{n:p[0] for n,p in PINS.items()},
         'receipts':{'input_sha256':input_hash,'composition_input_sha256':digest({'a_to_b':a,'b_to_c':b}),
          'composition_output_sha256':digest(composition),'selected_versions_sha256':digest([a['selected_version'],b['selected_version']]),
          'original_children_sha256':original_children_hash,'projected_children_sha256':digest(projected),
          'impact_input_sha256':impact_input_hash,'impact_output_sha256':digest(impact),
          'before_impact_sha256':impact['before']['sha256'],'after_impact_sha256':impact['after']['sha256']}}
    if len(canonical(out))>MAX_OUTPUT_BYTES:raise ValueError('output byte bound exceeded')
    return out

def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def _int(s):
    if len(s)>17:raise ValueError('integer token bound')
    x=int(s)
    if abs(x)>MAX_SAFE_INT:raise ValueError('integer shared-domain limit')
    return x
def _float(s):
    if len(s)>128:raise ValueError('real token bound')
    x=float(s)
    if not math.isfinite(x) or x==0.0:raise ValueError('real shared-domain limit')
    return x
def _constant(_):raise ValueError('nonfinite constant')
def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_INPUT_BYTES:raise ValueError('input byte bound')
    return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=_unique,parse_int=_int,parse_float=_float,parse_constant=_constant)

def main():
    try:payload=canonical(report(decode(sys.stdin.buffer.read(MAX_INPUT_BYTES+1))))
    except (ValueError,UnicodeError,OverflowError,RecursionError):
        sys.stderr.buffer.write(b'{"error":{"code":"INVALID_INPUT","message":"Expected valid bounded typed selected crosswalks, explicit mapped categories and flat records."}}\n');return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned dependency or integration invariant failed."}}\n');return 2
    sys.stdout.buffer.write(payload+b'\n');return 0

if __name__=='__main__':raise SystemExit(main())
