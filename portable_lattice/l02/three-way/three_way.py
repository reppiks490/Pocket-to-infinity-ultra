"""Fixed offline conservative three-way typed-multiset reconciliation preview."""
import collections
import hashlib
import json
import sys
from portable_lattice.l02 import multiset_delta as l02
from portable_lattice.l02.replay import replay_delta as l02r

MAX_INPUT=4*1024*1024
MAX_OUTPUT=4*1024*1024
MISSING=object()
STATES=('unchanged','left_only','right_only','same_change','conflict')

def canon(v):
    return l02._canonical(v).encode('utf-8')

def digest(v):
    return hashlib.sha256(canon(v)).hexdigest()

def bad():
    raise ValueError('Invalid or inconsistent three-way preview input.')

def _tokens(c):
    return [json.loads(token) for token in sorted(c) for _ in range(c[token])]

def _proof(before,after,keys):
    # The exact reviewed producer and replay consumer must agree on actual endpoints.
    delta=l02.compare(before,after,keys)
    receipt=l02r.replay(before,keys,delta)
    if canon(receipt['target'])!=canon(_tokens(l02r._row_counter(after,keys))):
        bad()
    if canon(receipt['inverse'])!=canon(_tokens(l02r._row_counter(before,keys))) or not receipt['inverse_verified']:
        bad()
    return {k:receipt[k] for k in ('original_row_multiset_sha256','target_row_multiset_sha256',
        'forward_report_sha256','inverse_report_sha256','inverse_verified','counts')}

def preview(base,left,right,key_fields,expected_receipt=MISSING):
    """Reconcile exact groups, withhold all merged rows if any key conflicts.

    Every input is validated, including rows irrelevant to a conflicting key.
    No pairing of duplicate occurrences or field-level conflict resolution.
    """
    l02._validate_keys(key_fields)
    fields=set();remaining=l02.MAX_BYTES;indexed=[]
    for rows in (base,left,right):
        groups,remaining=l02._index(rows,key_fields,fields,remaining)
        indexed.append(groups)
    B,L,R=indexed
    proofs={'base_to_left':_proof(base,left,key_fields),'base_to_right':_proof(base,right,key_fields)}
    groups=[];statuses=dict.fromkeys(STATES,0)
    result=collections.Counter()
    empty=collections.Counter()
    for key in sorted(set(B)|set(L)|set(R)):
        b,l,r=(g.get(key,empty) for g in (B,L,R))
        if l==b==r:status='unchanged';chosen=b
        elif l==r:status='same_change';chosen=l
        elif l==b:status='right_only';chosen=r
        elif r==b:status='left_only';chosen=l
        else:status='conflict';chosen=None
        statuses[status]+=1
        if chosen is not None:
            result.update(chosen)
        side_counts={n:sum(c.values()) for n,c in zip(('base','left','right'),(b,l,r))}
        side_digests={n:digest(_tokens(c)) for n,c in zip(('base','left','right'),(b,l,r))}
        groups.append({'key_sha256':digest(json.loads(key)),'status':status,
                       'counts':side_counts,'row_multiset_sha256':side_digests,
                       'duplicate_group':max(side_counts.values())>1,
                       'selected_count':None if chosen is None else sum(chosen.values()),
                       'selected_multiset_sha256':None if chosen is None else digest(_tokens(chosen))})
    # In a conflict result no partial merged rows or purported merge verification.
    merged=None;merged_proofs=None
    if not statuses['conflict']:
        if sum(result.values())>l02.MAX_RECORDS or sum(len(t.encode('utf-8'))*n for t,n in result.items())>l02.MAX_BYTES:
            bad()
        merged=_tokens(result)
        merged_proofs={name:_proof(rows,merged,key_fields) for name,rows in
                       [('base_to_merged',base),('left_to_merged',left),('right_to_merged',right)]}
    report={'schema':'pocket.lattice.l02.three_way_preview.v1',
            'scope':'Supplied typed multiset snapshots only; no source identity, chronology, authenticity, row-order or external mutation claim.',
            'merge_available':merged is not None,'key_fields_sha256':digest(key_fields),
            'rows':{'base':len(base),'left':len(left),'right':len(right)},
            'group_counts':statuses,'groups':groups,'branch_verification':proofs,
            'merged_rows':merged,'merged_verification':merged_proofs}
    encoded=canon(report)
    if len(encoded)>MAX_OUTPUT:bad()
    if expected_receipt is not MISSING:
        try:
            if type(expected_receipt) is not dict or canon(expected_receipt)!=encoded:bad()
        except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
            bad()
    return report

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:bad()
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=l02._object,
                       parse_int=l02._integer,parse_float=l02._real,parse_constant=l02._constant)
        required={'base','left','right','key_fields'}
        if type(req) is not dict or set(req) not in (required,required|{'expected_receipt'}):bad()
        output=canon(preview(**req))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact typed three-way preview input."}}\n')
        return 2
    sys.stdout.buffer.write(output+b'\n')
    return 0
if __name__=='__main__':raise SystemExit(main())
