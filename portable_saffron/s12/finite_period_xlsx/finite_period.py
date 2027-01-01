"""Exact finite abstract numeric sequence period audit, not prediction."""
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
def periods(a,p):
    if type(p) is not list or not 1<=len(p)<=64 or any(type(x) is not int or not 1<=x<len(a) for x in p) or len(set(p))!=len(p):raise ValueError('periods')
    return p
def evaluate(d):
    if type(d) is not dict or set(d)!={'values','periods'} or type(d['values']) is not list or not 2<=len(d['values'])<=128:raise ValueError('sequence schema')
    a=list(map(parse,d['values']));p=periods(a,d['periods']);n=len(a);out=[]
    for k in p:
        dif=[i for i in range(k,n) if a[i]!=a[i-k]]
        out.append(dict(period=k,comparisons=n-k,matches=n-k-len(dif),mismatches=len(dif),mismatch_indices=dif,compatible=not dif,whole_repeats=not dif and n%k==0,complete_blocks=n//k,remainder=n%k))
    return dict(values=list(map(str,a)),positions=n,candidates=out,least_compatible_tested=min((x['period'] for x in out if x['compatible']),default=None),least_compatible_whole_tested=min((x['period'] for x in out if x['whole_repeats']),default=None),scope='Finite supplied abstract sequence only. A tested period is compatible when every in-range shifted pair matches exactly; whole repeats additionally divide sequence length. No extrapolation, time or physical interpretation, prediction or financial use.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
