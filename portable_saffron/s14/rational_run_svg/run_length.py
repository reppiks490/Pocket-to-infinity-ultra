"""Exact run-length representation of abstract rational sequences."""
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
def evaluate(d):
    if type(d) is not dict or set(d)!={'values'} or type(d['values']) is not list or not 1<=len(d['values'])<=256:raise ValueError('sequence schema')
    a=list(map(parse,d['values']));runs=[];start=0
    for i in range(1,len(a)+1):
        if i==len(a) or a[i]!=a[start]:
            runs.append(dict(start=start,end=i,length=i-start,value=str(a[start])));start=i
    n=len(a);k=len(runs)
    return dict(values=list(map(str,a)),runs=runs,positions=n,run_count=k,transition_count=k-1,longest_run=max(r['length'] for r in runs),run_fraction=str(F(k,n)),scope='Abstract ordered rational values, canonical numeric equality rather than original spelling. Run fraction counts records, not byte compression. No temporal, physical, predictive or financial interpretation.')
def decode(d):
    if type(d) is not dict or set(d)!={'runs'} or type(d['runs']) is not list or not 1<=len(d['runs'])<=256:raise ValueError('run schema')
    out=[];prev=None
    for r in d['runs']:
        if type(r) is not dict or set(r)!={'start','end','length','value'} or any(type(r[k]) is not int for k in ('start','end','length')):raise ValueError('run record')
        # Canonical exact output can contain a longer numerator from an admitted decimal.
        v=r['value']
        if not isinstance(v,str) or len(v)>50 or not re.fullmatch(r'-?[0-9]+(?:/[1-9][0-9]*)?',v):raise ValueError('canonical value')
        q=F(v)
        if str(q)!=v or q==prev or abs(q)>=10**12 or not ((abs(q.numerator)<=999999999999 and q.denominator<=999999999999) or 10**12%q.denominator==0):raise ValueError('noncanonical or out-of-bounds run value')
        if r['start']!=len(out) or r['length']<1 or r['end']!=r['start']+r['length'] or r['end']>256:raise ValueError('run extent')
        out.extend([v]*r['length']);prev=q
    return out
if __name__=='__main__':
    try:
        d=load(sys.stdin.read(65537));print(json.dumps(decode(d) if type(d) is dict and set(d)=={'runs'} else evaluate(d),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
