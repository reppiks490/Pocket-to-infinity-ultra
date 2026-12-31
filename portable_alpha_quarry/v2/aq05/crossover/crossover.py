# AQ05 V2 balanced synthetic sequence design
"""Offline Williams design for ordinary non-clinical educational examples."""
import argparse
import collections
import csv
import hashlib
import json
import re
import sys

LIMIT = 65536
LABEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,47}\Z')

def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('duplicate JSON key')
        out[key] = value
    return out

def reject_constant(value):
    raise ValueError('nonfinite constant')

def design(payload):
    if not isinstance(payload, dict) or not set(payload) <= {'treatments','replicates','seed'}:
        raise ValueError('expected treatments, optional replicates and seed')
    labels = payload.get('treatments')
    if not isinstance(labels, list) or not 2 <= len(labels) <= 32:
        raise ValueError('2 to 32 treatments required')
    if any(not isinstance(x,str) or not LABEL.fullmatch(x) or x != x.strip() for x in labels):
        raise ValueError('labels must be conservative ASCII identifiers')
    if len(set(labels)) != len(labels):
        raise ValueError('duplicate treatments')
    rep = payload.get('replicates',1)
    if type(rep) is not int or not 1 <= rep <= 16:
        raise ValueError('replicates must be integer 1 to 16')
    seed = payload.get('seed','')
    if not isinstance(seed,str) or len(seed)>128 or not seed.isascii():
        raise ValueError('seed must be ASCII string up to 128 characters')
    n = len(labels)
    # Alternating low/high index ensures paired difference coverage.
    base = [0] + [(i+1)//2 if i%2 else n-i//2 for i in range(1,n)]
    templates = [base] if n%2 == 0 else [base,list(reversed(base))]
    canonical = [[(i+shift)%n for i in template] for template in templates for shift in range(n)]
    rows = []
    seed_bytes = seed.encode('ascii')
    for block in range(1,rep+1):
        # Only relabel treatments and reorder whole sequences; arbitrary period
        # permutation would destroy the directed carryover invariants.
        def key(domain, i):
            return hashlib.sha256(seed_bytes+b'\0'+domain+b'\0'+str(block).encode()+b'\0'+str(i).encode()).digest(), i
        label_order = sorted(range(n),key=lambda i:key(b'label',i)) if seed else list(range(n))
        seq_order = sorted(range(len(canonical)),key=lambda i:key(b'sequence',i)) if seed else list(range(len(canonical)))
        for q in seq_order:
            rows.append({'sequence_id':f'R{block:02d}-S{q+1:02d}','replicate':block,
                         'order':[labels[label_order[i]] for i in canonical[q]]})
    periods = [{t:0 for t in labels} for _ in range(n)]
    directed = {a:{b:0 for b in labels} for a in labels}
    for row in rows:
        order=row['order']
        for p,t in enumerate(order):
            periods[p][t]+=1
        for a,b in zip(order,order[1:]):
            directed[a][b]+=1
    multiplicity=rep*(1+n%2)
    balanced=(all(all(v==multiplicity for v in counts.values()) for counts in periods)
              and all(directed[a][b]==(multiplicity if a!=b else 0) for a in labels for b in labels)
              and all(len(row['order'])==n and set(row['order'])==set(labels) for row in rows))
    if not balanced:
        raise ValueError('internal balance validation failed')
    return {'schema':'aq05.williams.v1','treatments':labels,'replicates':rep,'seed':seed,
            'parity':'odd' if n%2 else 'even','sequences_per_replicate':len(canonical),
            'expected_off_diagonal_count':multiplicity,'adjacent_transitions':len(rows)*(n-1),
            'period_counts':periods,'directed_counts':directed,'balanced':balanced,
            'sequences':rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',action='store_true',help='sequence rows only, diagnostics in default JSON')
    args=parser.parse_args()
    try:
        raw=sys.stdin.buffer.read(LIMIT+1)
        if len(raw)>LIMIT:
            raise ValueError('input exceeds 64 KiB')
        payload=json.loads(raw.decode('utf-8'),object_pairs_hook=unique_object,parse_constant=reject_constant)
        result=design(payload)
    except (ValueError,UnicodeError,RecursionError) as exc:
        print('refused: '+str(exc),file=sys.stderr)
        return 2
    if args.csv:
        writer=csv.writer(sys.stdout,lineterminator='\n')
        writer.writerow(['sequence_id','replicate']+[f'period_{i+1}' for i in range(len(result['treatments']))])
        writer.writerows([r['sequence_id'],r['replicate'],*r['order']] for r in result['sequences'])
    else:
        print(json.dumps(result,indent=2,ensure_ascii=True,sort_keys=True))
    return 0

if __name__ == '__main__':
    sys.exit(main())
