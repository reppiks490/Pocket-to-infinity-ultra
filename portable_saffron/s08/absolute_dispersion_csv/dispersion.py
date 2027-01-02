"""Exact descriptive location and absolute deviations for supplied abstract values."""
import sys,json,re
from fractions import Fraction as F
TOKEN=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(s):
    if not isinstance(s,str) or not TOKEN.fullmatch(s):raise ValueError('bounded rational token')
    return F(s)
def load(s):
    if len(s)>65536:raise ValueError('input size')
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    def bad(_):raise ValueError('nonfinite')
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def median(a):
    a=sorted(a);n=len(a);return (a[(n-1)//2]+a[n//2])/2
def evaluate(d):
    if type(d) is not dict or set(d)!={'values'} or type(d['values']) is not list or not 1<=len(d['values'])<=128:raise ValueError('schema')
    a=list(map(parse,d['values']));n=len(a);mu=sum(a,F(0))/n;med=median(a);x=[abs(v-mu) for v in a];y=[abs(v-med) for v in a]
    return dict(count=n,mean=str(mu),median=str(med),mean_absolute_deviation_about_mean=str(sum(x,F(0))/n),mean_absolute_deviation_about_median=str(sum(y,F(0))/n),median_absolute_deviation=str(median(y)),range=str(max(a)-min(a)),rows=[dict(index=i,value=str(v),absolute_from_mean=str(x[i]),absolute_from_median=str(y[i])) for i,v in enumerate(a)],scope='Descriptive unscaled exact location and absolute deviations of supplied abstract rational values. Median is midpoint of two central values for even count; MAD is median of absolute distances from median, not a scaled estimate or anomaly classifier. No inference, personal scoring, physical/safety-critical or financial interpretation.')
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
