"""Equivalent exact abstract dispersion using one shared integer scale."""
import json,sys
from math import lcm
from fractions import Fraction as F
from dispersion import parse,load
SCOPE='Descriptive unscaled exact location and absolute deviations of supplied abstract rational values. Median is midpoint of two central values for even count; MAD is median of absolute distances from median, not a scaled estimate or anomaly classifier. No inference, personal scoring, physical/safety-critical or financial interpretation.'
def mid_sum(x):
    a=sorted(x);n=len(a);return a[(n-1)//2]+a[n//2]
def evaluate(d):
    if type(d) is not dict or set(d)!={'values'} or type(d['values']) is not list or not 1<=len(d['values'])<=128:raise ValueError('schema')
    a=list(map(parse,d['values']));n=len(a);D=lcm(*(v.denominator for v in a))
    b=[v.numerator*(D//v.denominator) for v in a];s=sum(b);m=mid_sum(b)
    u=[abs(n*v-s) for v in b];v=[abs(2*x-m) for x in b]
    return dict(count=n,mean=str(F(s,n*D)),median=str(F(m,2*D)),mean_absolute_deviation_about_mean=str(F(sum(u),n*n*D)),mean_absolute_deviation_about_median=str(F(sum(v),2*n*D)),median_absolute_deviation=str(F(mid_sum(v),4*D)),range=str(F(max(b)-min(b),D)),rows=[dict(index=i,value=str(x),absolute_from_mean=str(F(u[i],n*D)),absolute_from_median=str(F(v[i],2*D))) for i,x in enumerate(a)],scope=SCOPE)
if __name__=='__main__':
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
