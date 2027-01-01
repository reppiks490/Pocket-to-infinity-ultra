"""Exact abstract numerical order audit, not a ranking of people or prediction."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(v):
    if not isinstance(v,str) or not NUM.fullmatch(v):raise ValueError('bounded rational token')
    return F(v)
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite')
    return json.loads(s,object_pairs_hook=unique,parse_constant=bad)
def analyze(a):
    # a is a bounded list of exact fractions or None, preserving original positions.
    records=[];less=equal=greater=0
    for i,x in enumerate(a):
        earlier=[v for v in a[:i] if v is not None] if x is not None else []
        l=sum(v<x for v in earlier);e=sum(v==x for v in earlier);g=sum(v>x for v in earlier)
        less+=l;equal+=e;greater+=g
        records.append(dict(index=i,value=str(x) if x is not None else None,earlier_less=l if x is not None else None,earlier_equal=e if x is not None else None,earlier_greater=g if x is not None else None))
    k=sum(v is not None for v in a);p=k*(k-1)//2
    assert less+equal+greater==p
    return dict(records=records,observed_count=k,pairs=p,less=less,equal=equal,greater=greater,inversion_fraction=str(F(greater,p)) if p else None,nondecreasing=greater==0 if k else None,stable_sorted_indices=sorted((i for i,x in enumerate(a) if x is not None),key=lambda i:a[i]))
def evaluate(d):
    if type(d) is not dict or set(d)!={'values'} or type(d['values']) is not list or not 1<=len(d['values'])<=128:raise ValueError('order schema')
    r=analyze(list(map(parse,d['values'])))
    return dict(**r,scope='All earlier/later position pairs, exact rational values. Inversion fraction uses all pairs including ties, null if no pairs. Stable increasing sort preserves original order of equal values. Abstract numeric sequences only; no ranking people, inference, prediction, physical/time or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
