"""Exact descriptive paired midrank agreement; no inference or prediction."""
import re,json,sys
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
def ranks(x):
    idx=sorted(range(len(x)),key=lambda i:x[i]);out=[None]*len(x);i=0
    while i<len(idx):
        j=i+1
        while j<len(idx) and x[idx[j]]==x[idx[i]]:j+=1
        mid=F(i+1+j,2)
        for k in idx[i:j]:out[k]=mid
        i=j
    return out
def calculate(pairs):
    n=len(pairs);x=[p[0] for p in pairs];y=[p[1] for p in pairs];rx=ranks(x);ry=ranks(y);mid=F(n+1,2)
    a=[v-mid for v in rx];b=[v-mid for v in ry]
    cross=sum((u*v for u,v in zip(a,b)),F(0));xx=sum((v*v for v in a),F(0));yy=sum((v*v for v in b),F(0))
    status='insufficient_pairs' if n<2 else 'constant_rank' if not xx or not yy else 'defined'
    sq=cross*cross/(xx*yy) if status=='defined' else None
    sign=(1 if cross>0 else -1 if cross<0 else 0) if sq is not None else None
    return dict(pairs=n,rows=[dict(index=i,x=str(x[i]),y=str(y[i]),rank_x=str(rx[i]),rank_y=str(ry[i]),centered_product=str(a[i]*b[i])) for i in range(n)],cross=str(cross),sum_x_square=str(xx),sum_y_square=str(yy),status=status,sign=sign,squared_agreement=str(sq) if sq is not None else None,scope='Descriptive Spearman midrank agreement of supplied matched abstract pairs. Exact signed square-root represented by sign and squared magnitude. No p-value, inference, fitting, prediction, physical or financial interpretation.')
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={'pairs'} or not isinstance(d['pairs'],list) or not 1<=len(d['pairs'])<=64:raise ValueError('pair schema/count')
    a=[]
    for p in d['pairs']:
        if not isinstance(p,list) or len(p)!=2:raise ValueError('pair shape')
        a.append(tuple(map(parse,p)))
    return calculate(a)
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
