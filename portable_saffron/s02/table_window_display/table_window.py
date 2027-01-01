"""Exact rectangular selections of abstract tabular numbers; no spatial meaning."""
import json,sys,re
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(v):
    if not isinstance(v,str) or not NUM.fullmatch(v):raise ValueError('bounded rational required')
    return F(v)
def bounded(v):
    if v.numerator.bit_length()>3300 or v.denominator.bit_length()>3300:raise ValueError('exact aggregate size')
    return v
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
def settings(d):
    if not isinstance(d,dict) or set(d)!={'table','windows'}:raise ValueError('schema')
    a,q=d['table'],d['windows']
    if not isinstance(a,list) or not 1<=len(a)<=16 or not isinstance(a[0],list) or not 1<=len(a[0])<=16:raise ValueError('dimensions')
    h,w=len(a),len(a[0])
    if any(not isinstance(r,list) or len(r)!=w for r in a):raise ValueError('rectangular table')
    if not isinstance(q,list) or not 1<=len(q)<=32:raise ValueError('windows count')
    for v in q:
        if not isinstance(v,list) or len(v)!=4 or any(type(x)is not int for x in v):raise ValueError('window schema')
        i,j,k,l=v
        if not (0<=i<k<=h and 0<=j<l<=w):raise ValueError('window bounds')
    return a,q,h,w
def prefix(a):
    h,w=len(a),len(a[0]);p=[[F(0)]*(w+1) for _ in range(h+1)]
    for i,row in enumerate(a):
        subtotal=F(0)
        for j,v in enumerate(row):
            subtotal=bounded(subtotal+v);p[i+1][j+1]=bounded(p[i][j+1]+subtotal)
    return p
def subtotal(p,v):
    i,j,k,l=v
    return bounded(p[k][l]-p[i][l]-p[k][j]+p[i][j])
def evaluate(d):
    a,q,h,w=settings(d);a=[list(map(parse,row)) for row in a];p=prefix(a);out=[]
    for i,v in enumerate(q):
        n=(v[2]-v[0])*(v[3]-v[1]);s=subtotal(p,v)
        out.append(dict(index=i,window=v,cells=n,total=str(s),mean=str(bounded(s/n))))
    return dict(rows=h,columns=w,table=[[str(x) for x in r] for r in a],windows=out,scope='Zero-based half-open row and column selections of user-supplied abstract numbers. Overlaps are independent, not a disjoint partition. No physical, geographic, temporal, predictive or consequential interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
