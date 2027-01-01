"""Exact formal Bernstein basis conversion and half-interval enclosure on [0,1]."""
import sys,json,re
from fractions import Fraction as F
from math import comb
TOKEN=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(x):
    if not isinstance(x,str) or not TOKEN.fullmatch(x):raise ValueError('bounded rational token')
    return F(x)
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
def convert(a,n):
    return [sum((a[j]*F(comb(i,j),comb(n,j)) for j in range(min(i,len(a)-1)+1)),F(0)) for i in range(n+1)]
def split(b):
    levels=[b]
    while len(levels[-1])>1:
        a=levels[-1];levels.append([(x+y)/2 for x,y in zip(a,a[1:])])
    return [a[0] for a in levels],[a[-1] for a in reversed(levels)]
def bounds(b):return [str(min(b)),str(max(b))]
def evaluate(d):
    if type(d) is not dict or set(d)!={'power','degree','queries'} or type(d['power']) is not list or not 1<=len(d['power'])<=13 or type(d['degree']) is not int or not len(d['power'])-1<=d['degree']<=12 or type(d['queries']) is not list or not 1<=len(d['queries'])<=64:raise ValueError('schema')
    a=list(map(parse,d['power']));n=d['degree'];q=list(map(parse,d['queries']))
    if any(t<0 or t>1 for t in q):raise ValueError('query outside unit interval')
    b=convert(a,n);left,right=split(b);out=[]
    for i,t in enumerate(q):
        v=sum((x*t**j for j,x in enumerate(a)),F(0));h=left if t<=F(1,2) else right
        assert min(h)<=v<=max(h)
        out.append(dict(index=i,t=str(t),value=str(v),half='left' if t<=F(1,2) else 'right',half_bounds=bounds(h)))
    return dict(power=list(map(str,a)),degree=n,bernstein=list(map(str,b)),global_bounds=bounds(b),left=list(map(str,left)),right=list(map(str,right)),left_bounds=bounds(left),right_bounds=bounds(right),subdivision_bounds=bounds(left+right),queries=out,scope='Formal supplied rational polynomial on abstract unit interval. Bernstein convex hull gives an enclosure, not generally exact extrema. Fixed midpoint subdivision, no extrapolation, physical geometry, targeting, prediction or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
