"""Exact descriptive comparison of supplied abstract count-table margins."""
import sys,json
from fractions import Fraction as F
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
def count(v):
    if type(v) is not int or not 0<=v<10**12:raise ValueError('bounded integer count')
    return v
def shape(m):
    if type(m) is not list or not 2<=len(m)<=16 or type(m[0]) is not list or not 2<=len(m[0])<=16 or any(type(row) is not list or len(row)!=len(m[0]) for row in m):raise ValueError('table shape')
    return len(m),len(m[0])
def evaluate(d):
    if type(d) is not dict or set(d)!={'counts'}:raise ValueError('schema')
    m=d['counts'];n,k=shape(m);a=[[count(v) for v in row] for row in m]
    rs=list(map(sum,a));cs=list(map(sum,zip(*a)));total=sum(rs);out=[];metric=F(0);zeros=0
    for i,row in enumerate(a):
        for j,v in enumerate(row):
            e=F(rs[i]*cs[j],total) if total else None;delta=F(v)-e if e is not None else None;part=delta*delta/e if e else None
            if e==0:zeros+=1
            if part is not None:metric+=part
            out.append(dict(row=i,column=j,count=v,expected=str(e) if e is not None else None,residual=str(delta) if delta is not None else None,contribution=str(part) if part is not None else None))
    return dict(rows=n,columns=k,total=total,row_totals=rs,column_totals=cs,zero_expected_cells=zeros if total else None,descriptive_chi_square=str(metric) if total else None,cells=out,scope='Supplied abstract nonnegative integer counts. Expected count is row total times column total divided by grand total (descriptive product-of-margins reference). Zero-expected contributions unavailable and excluded; all-zero table has no expected reference. No statistical significance, p-values, population inference, personal ranking or prediction.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
