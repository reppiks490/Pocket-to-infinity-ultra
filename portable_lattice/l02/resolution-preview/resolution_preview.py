"""Fixed offline caller-decision reconciliation preview; never changes snapshots."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS={
    'portable_lattice/l02/multiset_delta.py':'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347',
    'portable_lattice/l02/replay/replay_delta.py':'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61',
    'portable_lattice/l02/three-way/three_way.py':'5ba267cd9dd8b57d6ad0eb02c67c00852a2e04ece7ea297114e2301f006409d6'}
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact caller-decision reconciliation preview."}}\n'
SIDES=('base','left','right')
MAX_INPUT=4*1024*1024
MAX_OUTPUT=4*1024*1024

def bad():raise ValueError('Invalid resolution preview.')

# These names, dependency paths and activation order are literal. Verify every
# source once and compile the same bytes held in memory. No import search or
# bytecode cache is used for any of the three reviewed original modules.
# This is a fixed fresh-process loader, not arbitrary code activation.
def _load_reviewed():
    modules=(
        ('portable_lattice.l02.multiset_delta','portable_lattice/l02/multiset_delta.py'),
        ('portable_lattice.l02.replay.replay_delta','portable_lattice/l02/replay/replay_delta.py'),
        ('_lattice_l02_three_way_reviewed','portable_lattice/l02/three-way/three_way.py'),
    )
    packages=('portable_lattice','portable_lattice.l02','portable_lattice.l02.replay')
    if any(n in sys.modules for n in (*packages,*(n for n,_ in modules))):bad()
    # Nothing is installed into sys.modules or executed before all pins match.
    reviewed=[]
    for name,relative in modules:
        path=ROOT/relative
        source=path.read_bytes()
        if hashlib.sha256(source).hexdigest()!=PINS[relative]:bad()
        reviewed.append((name,path,source))
    compiled=[(n,p,compile(b,str(p),'exec',dont_inherit=True)) for n,p,b in reviewed]
    # Supply inert namespace packages for original fixed imports, with empty
    # search paths. No package __init__.py or third-party hook is executed.
    for name in packages:
        package=types.ModuleType(name)
        package.__package__=name
        package.__path__=[]
        sys.modules[name]=package
        if '.' in name:
            parent,child=name.rsplit('.',1);setattr(sys.modules[parent],child,package)
    loaded=[]
    for name,path,code in compiled:
        module=types.ModuleType(name)
        module.__package__=name.rpartition('.')[0]
        module.__file__=str(path)
        sys.modules[name]=module
        if '.' in name:
            parent,child=name.rsplit('.',1);setattr(sys.modules[parent],child,module)
        # Exact SHA-checked literal source bytes, not input-selected paths,
        # names, source text, or cached bytecode.
        exec(code,module.__dict__)
        loaded.append(module)
    return tuple(loaded)
try:
    l02,l02r,old=_load_reviewed()
except (OSError,ValueError,SyntaxError):
    sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def sha(v):return old.digest(v)
def canon(v):return old.canon(v)
def hexsha(v):return type(v) is str and re.fullmatch(r'[0-9a-f]{64}',v) is not None

def resolve(req):
    if type(req) is not dict or set(req)!={'base','left','right','key_fields','snapshot_sha256','receipt_sha256','choices'}:bad()
    snaps=[req[s] for s in SIDES];keys=req['key_fields']
    prior=old.preview(*snaps,keys)
    if not hexsha(req['receipt_sha256']) or sha(prior)!=req['receipt_sha256']:bad()
    supplied=req['snapshot_sha256']
    if type(supplied) is not dict or set(supplied)!=set(SIDES) or any(not hexsha(v) for v in supplied.values()):bad()
    actual={s:sha(old._tokens(l02r._row_counter(rows,keys))) for s,rows in zip(SIDES,snaps)}
    if supplied!=actual:bad()
    groups=prior['groups'];byhash={g['key_sha256']:g for g in groups}
    if len(byhash)!=len(groups):bad()
    conflicts={g['key_sha256']:g for g in groups if g['status']=='conflict'}
    choices=req['choices']
    if type(choices) is not list or len(choices)!=len(conflicts):bad()
    decisions={}
    for d in choices:
        if type(d) is not dict or set(d)!={'key_sha256','group_sha256','choice'}:bad()
        key=d['key_sha256'];side=d['choice']
        if not hexsha(key) or key not in conflicts or key in decisions or not hexsha(d['group_sha256']) or d['group_sha256']!=sha(conflicts[key]) or type(side) is not str or side not in SIDES:bad()
        decisions[key]=side
    indexed=[]; fields=set();rem=l02.MAX_BYTES
    for rows in snaps:
        g,rem=l02._index(rows,keys,fields,rem);indexed.append(g)
    empty=collections.Counter();result=collections.Counter();resolved=[]
    for key in sorted(set().union(*indexed)):
        keyhash=sha(json.loads(key));g=byhash[keyhash]
        b,l,r=(i.get(key,empty) for i in indexed)
        counts={s:sum(c.values()) for s,c in zip(SIDES,(b,l,r))}
        digests={s:sha(old._tokens(c)) for s,c in zip(SIDES,(b,l,r))}
        if counts!=g['counts'] or digests!=g['row_multiset_sha256']:bad()
        status=g['status']
        if status=='conflict':
            side=decisions[keyhash];chosen=dict(zip(SIDES,(b,l,r)))[side]
            resolved.append(dict(key_sha256=keyhash,group_sha256=sha(g),choice=side,selected_count=sum(chosen.values()),selected_multiset_sha256=sha(old._tokens(chosen))))
        else:
            side={'unchanged':'base','same_change':'left','left_only':'left','right_only':'right'}[status]
            chosen=dict(zip(SIDES,(b,l,r)))[side]
            if sum(chosen.values())!=g['selected_count'] or sha(old._tokens(chosen))!=g['selected_multiset_sha256']:bad()
        result.update(chosen)
    merged=l02r._rows(result)
    if sum(result.values())!=len(merged):bad()
    proofs={s+'_to_merged':old._proof(rows,merged,keys) for s,rows in zip(SIDES,snaps)}
    # Chosen conflict counts, preserved nonconflict counts and exact replay
    # agree with every final occurrence, not just a key count.
    expected_count=sum(g['selected_count'] for g in groups if g['status']!='conflict')+sum(r['selected_count'] for r in resolved)
    if expected_count!=len(merged):bad()
    report=dict(schema='pocket.lattice.l02.caller_decision_preview.v1',
        scope='Explicit caller choices over exact supplied typed multisets; no automatic choice, mutation, chronology, authenticity or authorization claim.',
        key_fields_sha256=prior['key_fields_sha256'],snapshot_sha256=actual,receipt_sha256=sha(prior),
        source_group_counts=prior['group_counts'],resolved_conflicts=len(resolved),decisions=resolved,
        merged_multiset_sha256=sha(merged),merged_rows=merged,merged_verification=proofs,
        automatic_conflict_resolution=False,external_mutation=False)
    if len(canon(report))>MAX_OUTPUT:bad()
    return report

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:bad()
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=l02._object,
                       parse_int=l02._integer,parse_float=l02._real,parse_constant=l02._constant)
        output=canon(resolve(req))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError,KeyError):
        sys.stderr.buffer.write(ERROR); return 2
    sys.stdout.buffer.write(output+b'\n')
    return 0
if __name__=='__main__':raise SystemExit(main())
