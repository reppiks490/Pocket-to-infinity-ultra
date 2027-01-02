"""Exact within/between-category pair proportions for supplied abstract counts."""
import json,re,sys
from fractions import Fraction as F
ID=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,31}\Z')
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    return json.loads(s,object_pairs_hook=pairs)
def evaluate(d):
    if type(d) is not dict or set(d)!={'categories'} or type(d['categories']) is not list or not 1<=len(d['categories'])<=128:raise ValueError('schema')
    seen=set();rows=[]
    for x in d['categories']:
        if type(x) is not dict or set(x)!={'id','count'} or not isinstance(x['id'],str) or not ID.fullmatch(x['id']) or x['id'] in seen or type(x['count']) is not int or not 0<=x['count']<=999999999999:raise ValueError('category')
        seen.add(x['id']);rows.append(dict(x))
    n=sum(x['count'] for x in rows);sq=sum(x['count']**2 for x in rows);ordered=n*(n-1);same_no=sq-n
    def frac(a,b):return str(F(a,b)) if b else None
    for x in rows:
        k=x['count'];x.update(share=frac(k,n),same_with=frac(k*k,n*n),same_without=frac(k*(k-1),ordered))
    return dict(total=n,declared_categories=len(rows),nonempty_categories=sum(x['count']>0 for x in rows),sum_count_squares=sq,ordered_pairs_without=ordered,same_pairs_without=same_no,different_pairs_without=ordered-same_no,same_with_replacement=frac(sq,n*n),different_with_replacement=frac(n*n-sq,n*n),same_without_replacement=frac(same_no,ordered),different_without_replacement=frac(ordered-same_no,ordered),effective_categories=frac(n*n,sq),rows=rows,scope='Descriptive proportions of abstract supplied category counts only; exact two-draw conventions with or without replacement. Empty population or fewer than two items yields unavailable where undefined; no inferred counts, individual ranking, sensitive classification, prediction, physical or financial use.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),indent=2,sort_keys=True,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
