"""Compare two exact supplied chains relative to one declared anchor."""
import base64
import collections
import hashlib
import json
from pathlib import Path
import struct
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l05/payload-chain/payload_chain.py',11814,'eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710'),
('portable_lattice/l05/revision_audit.py',6903,'d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded same-anchor supplied-chain comparison."}}\n'
MAX_WIRE=4*1024*1024
MAX_PAYLOAD_TOTAL=2*1024*1024
MAX_ROWS=256
MAX_OUTPUT=1024*1024
SIDES=('left','right')
def check(ok):
    if not ok:raise ValueError('invalid anchored fork request')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def _load():
    # All exact literal sources verified before activation. A's own reviewed
    # loader separately rechecks sibling bytes and compiles those same bytes.
    verified=[]
    for relative,size,pin in PINS:
        p=ROOT/relative
        with p.open('rb') as stream:raw=stream.read(size+1)
        check(len(raw)==size and sha(raw)==pin);verified.append((p,raw))
    p,raw=verified[0];name='_lattice_l05_v3_b_reviewed_payload_chain'
    check(name not in sys.modules)
    module=types.ModuleType(name);module.__file__=str(p);sys.modules[name]=module
    exec(compile(raw,str(p),'exec',dont_inherit=True),module.__dict__)
    return module
try:A=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def _oracle(q,receipt):
    """Independent struct-framing oracle for the contiguous anchored prefix."""
    entity=q['entity_id'].encode('utf-8');anchor=q['anchor'];prev=anchor['entry_sha256'];coordinate=anchor['sequence'];end=q['expected_end']
    grouped=collections.defaultdict(list);rid_tokens=collections.defaultdict(set)
    for row in q['entries']:
        seq=row['sequence'];rid=row['revision_id'];payload=base64.b64decode(row['payload_base64'],validate=True)
        pd=sha(payload);ident=rid.encode('utf-8')
        message=(b'pocket.lattice.l05.payload-chain.v1\0'+struct.pack('>I',len(entity))+entity+
                 struct.pack('>Q',seq)+struct.pack('>I',len(ident))+ident+struct.pack('>Q',len(payload))+
                 bytes.fromhex(pd)+bytes.fromhex(row['previous_entry_sha256']))
        actual=sha(message)
        errors=[]
        if pd!=row['payload_sha256']:errors.append('PAYLOAD_DIGEST_MISMATCH')
        if actual!=row['entry_sha256']:errors.append('ENTRY_DIGEST_MISMATCH')
        grouped[seq].append((row,pd,actual,errors))
        rid_tokens[rid].add((seq,row['payload_sha256']))
    global_conflicts={rid for rid,v in rid_tokens.items() if len(v)>1}
    prefix=[];first=None
    for seq,rows in sorted(grouped.items()):
        if seq!=coordinate+1:
            first=dict(sequence=coordinate+1,reasons=['MISSING_COORDINATE']);break
        errors=set(e for row,pd,actual,es in rows for e in es)
        if len(rows)>1:errors.add('DUPLICATE_COORDINATE')
        if any(row['revision_id'] in global_conflicts for row,pd,actual,es in rows):errors.add('REVISION_ID_CONFLICT')
        if errors:
            first=dict(sequence=seq,reasons=sorted(errors));break
        row,pd,actual,_=rows[0]
        if row['previous_entry_sha256']!=prev:
            first=dict(sequence=seq,reasons=['ANCHOR_LINK_MISMATCH' if coordinate==anchor['sequence'] else 'PREVIOUS_LINK_MISMATCH']);break
        prefix.append(dict(sequence=seq,entry_sha256=actual,payload_sha256=pd,private_exact_entry=canon(row)))
        coordinate=seq;prev=actual
    if first is None and coordinate<end:first=dict(sequence=coordinate+1,reasons=['MISSING_COORDINATE'])
    expected_prefix=dict(start=anchor['sequence']+1 if prefix else None,end=coordinate if prefix else None,count=len(prefix),last_entry_sha256=prev)
    check(receipt['anchored_prefix']==expected_prefix and receipt['first_break']==first)
    check(receipt['status']==('complete_relative_to_supplied_anchor' if first is None else 'break_detected'))
    check(receipt['counts']['anchored_coordinates']==len(prefix) and receipt['counts']['expected_coordinates']==end-anchor['sequence'])
    return prefix

def audit(req):
    exact(req,('left','right','receipt_sha256'));exact(req['receipt_sha256'],SIDES)
    chains=[req[s] for s in SIDES]
    for q in chains:
        exact(q,('entity_id','anchor','expected_end','entries'));exact(q['anchor'],('sequence','entry_sha256'))
        check(type(q['entries']) is list and len(q['entries'])<=MAX_ROWS)
    check(chains[0]['entity_id']==chains[1]['entity_id'] and canon(chains[0]['anchor'])==canon(chains[1]['anchor']))
    check(len(canon(req))<=MAX_WIRE)
    receipts=[A.audit(q) for q in chains]
    actual={s:digest(r) for s,r in zip(SIDES,receipts)}
    check(req['receipt_sha256']==actual)
    check(sum(r['counts']['supplied_payload_bytes'] for r in receipts)<=MAX_PAYLOAD_TOTAL)
    prefixes=[_oracle(q,r) for q,r in zip(chains,receipts)]
    anchor=chains[0]['anchor'];common=0;divergence=None
    for a,b in zip(*prefixes):
        check(a['sequence']==b['sequence'])
        if a['entry_sha256']!=b['entry_sha256']:
            divergence=dict(sequence=a['sequence'],left_entry_sha256=a['entry_sha256'],right_entry_sha256=b['entry_sha256'],left_payload_sha256=a['payload_sha256'],right_payload_sha256=b['payload_sha256']);break
        # Identical entry digest also binds the framed payload digest;
        # explicitly compare it rather than silently conflating types.
        check(a['payload_sha256']==b['payload_sha256'] and a['private_exact_entry']==b['private_exact_entry']);common+=1
    last=anchor['entry_sha256'] if not common else prefixes[0][common-1]['entry_sha256']
    qualified=all(r['first_break'] is None for r in receipts)
    if not qualified:status='unqualified'
    elif divergence is not None:status='anchored_fork'
    elif len(prefixes[0])>len(prefixes[1]):status='left_extends_right'
    elif len(prefixes[1])>len(prefixes[0]):status='right_extends_left'
    else:status='identical'
    # A full relationship classification requires *both* entire declared
    # windows anchored. A mismatch before a later break is retained only as
    # bounded observed anchored-prefix divergence, not a qualified fork.
    summary={}
    for s,q,r,p in zip(SIDES,chains,receipts,prefixes):
        summary[s]=dict(input_sha256=digest(q),receipt_sha256=digest(r),expected_end=q['expected_end'],status=r['status'],counts=r['counts'],first_break=r['first_break'],anchored_prefix=r['anchored_prefix'])
    result=dict(schema='pocket.lattice.l05.anchored_fork.v1',
        scope='Two supplied same-entity chains relative to identical caller-declared anchor; no external historical truth, chronology, ownership, actor, deletion or immutability. Entire-window relationship requires both complete; no gap bridging.',
        input_sha256=digest(req),entity_sha256=sha(chains[0]['entity_id'].encode('utf-8')),anchor=anchor,
        receipt_sha256=actual,classification=status,relationship_qualified=qualified,
        common_anchored_prefix=dict(start=anchor['sequence']+1 if common else None,end=anchor['sequence']+common if common else None,count=common,last_entry_sha256=last),
        first_anchored_divergence=divergence,common_observed_prefix_exists=bool(common),
        side_summaries=summary,independent_prefix_digest_oracle_agreement=True,
        source_authenticity_verified=False,source_completeness_verified=False,immutability_verified=False,deletion_verified=False,actor_inferred=False,raw_payload_disclosed=False)
    check(len(canon(result))<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=A._pairs,parse_int=A._integer,parse_float=A._forbidden,parse_constant=A._forbidden)
        out=audit(req)
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError,struct.error,RuntimeError):
        sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(out)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
