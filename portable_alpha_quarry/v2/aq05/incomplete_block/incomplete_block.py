# AQ05 V2 resolvable incomplete block design
"""Ordinary synthetic materials/classroom design via prime-order affine planes."""
import argparse
import collections
import csv
import hashlib
import itertools
import json
import re
import sys
PRIMES={2,3,5,7,11,13}
LABEL=re.compile(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,47}\Z')
def require(ok,code):
    if not ok:raise ValueError(code)
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate_json_key')
        d[k]=v
    return d
def bad(_):raise ValueError('nonfinite_json')
def generate(req):
    require(isinstance(req,dict) and set(req) <= {'order','treatments','seed'},'unknown_keys')
    p=req.get('order'); require(type(p) is int and p in PRIMES,'unsupported_prime_order')
    names=req.get('treatments')
    require(isinstance(names,list) and len(names)==p*p,'requires_order_squared_treatments')
    require(all(isinstance(v,str) and LABEL.fullmatch(v) and v==v.strip() for v in names),'invalid_label')
    require(len(set(names))==len(names),'duplicate_labels')
    seed=req.get('seed','')
    require(isinstance(seed,str) and len(seed)<=128 and seed.isascii(),'invalid_seed')
    def order(items,domain):
        if not seed:return list(items)
        return sorted(items,key=lambda i:(hashlib.sha256(seed.encode()+b'\0'+domain.encode()+b'\0'+str(i).encode()).digest(),i))
    # Points (x,y) over Z/pZ: a finite affine plane since p is prime.
    # Vertical lines x=b and all slope/intercept lines y=m*x+b.
    # Each direction is a parallel class partitioning all p^2 points.
    point_order=order(range(p*p),'labels')
    label=lambda x,y:names[point_order[x*p+y]]
    blocks=[]
    for direction in order(range(p+1),'directions'):
        cid=f'C{direction+1:02d}'
        for intercept in order(range(p),f'blocks-{direction}'):
            members=([label(intercept,y) for y in range(p)] if direction==p else
                     [label(x,(direction*x+intercept)%p) for x in range(p)])
            blocks.append({'parallel_class_id':cid,'block_id':f'{cid}-B{intercept+1:02d}','treatments':members})
    # Count generated membership, not merely the theoretical parameters.
    reps=collections.Counter()
    pairs=collections.Counter()
    byclass=collections.defaultdict(list)
    for b in blocks:
        row=b['treatments']
        require(len(row)==p and len(set(row))==p,'internal_block_invariant')
        reps.update(row)
        pairs.update(frozenset(pair) for pair in itertools.combinations(row,2))
        byclass[b['parallel_class_id']].append(row)
    classes=[]
    for cid,rows in sorted(byclass.items()):
        partition=(len(rows)==p and collections.Counter(itertools.chain.from_iterable(rows))=={t:1 for t in names})
        classes.append({'parallel_class_id':cid,'block_count':len(rows),'partition':partition})
    total_pairs=p*p*(p*p-1)//2
    missing=total_pairs-len(pairs)
    repeated=sum(n-1 for n in pairs.values())
    allclasses=len(classes)==p+1 and all(x['partition'] for x in classes)
    balanced=(missing==0 and repeated==0 and allclasses and len(blocks)==p*(p+1) and reps=={t:p+1 for t in names})
    require(balanced,'internal_balance_invariant')
    return {'schema':'aq05.affine-bibd.v1','order':p,'seed':seed,'treatments':names,
            'parameters':{'v':p*p,'b':p*(p+1),'r':p+1,'k':p,'lambda':1},
            'blocks':blocks,'diagnostics':{'balanced':balanced,'all_parallel_classes_partition':allclasses,
              'distinct_pairs':len(pairs),'missing_pairs':missing,'repeated_pairs':repeated,
              'treatment_replications':dict(reps),'parallel_classes':classes}}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',action='store_true')
    args=parser.parse_args()
    try:
        raw=sys.stdin.buffer.read(65537)
        require(len(raw)<=65536,'input_limit')
        result=generate(json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print('refused: '+str(exc),file=sys.stderr);return 2
    if args.csv:
        w=csv.writer(sys.stdout,lineterminator='\n')
        w.writerow(['parallel_class_id','block_id']+[f'member_{i+1}' for i in range(result['order'])])
        w.writerows([b['parallel_class_id'],b['block_id'],*b['treatments']] for b in result['blocks'])
    else:
        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 0
if __name__=='__main__':sys.exit(main())
