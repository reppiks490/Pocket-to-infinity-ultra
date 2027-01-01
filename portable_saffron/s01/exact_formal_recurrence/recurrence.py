"""Exact finite formal affine recurrence worksheet, no fitting or prediction."""
import json,sys,re
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(v):
    if not isinstance(v,str) or not NUM.fullmatch(v):raise ValueError('bounded rational required')
    return F(v)
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite')
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def bounded(x):
    if len(str(x.numerator).lstrip('-'))>1024 or len(str(x.denominator))>1024:raise ValueError('exact result size')
    return x
def settings(d):
    if not isinstance(d,dict) or set(d)!={'coefficients','seeds','bias','terms'}:raise ValueError('schema')
    c,s,n=d['coefficients'],d['seeds'],d['terms']
    if not isinstance(c,list) or not 1<=len(c)<=8 or not isinstance(s,list) or len(s)!=len(c):raise ValueError('order/seed count')
    if type(n) is not int or not len(c)<=n<=32:raise ValueError('term count')
    return list(map(parse,c)),s,parse(d['bias']),n
def evaluate(d):
    c,s,b,n=settings(d);v=list(map(parse,s));k=len(c);rows=[]
    for i in range(k,n):
        contrib=[bounded(w*v[i-j-1]) for j,w in enumerate(c)]
        value=bounded(sum(contrib,b));v.append(value)
        rows.append(dict(index=i,previous_indices=list(range(i-1,i-k-1,-1)),contributions=list(map(str,contrib)),bias=str(b),value=str(value)))
    return dict(order=k,coefficients=list(map(str,c)),seeds=list(map(str,v[:k])),bias=str(b),terms=n,values=list(map(str,v)),rows=rows,scope='Finite formal recurrence from supplied coefficients and seeds, not fitted or extrapolated from observations; no physical, time or predictive interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
