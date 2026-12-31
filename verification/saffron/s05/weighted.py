import json,platform
from fractions import Fraction as F
from itertools import accumulate
# Population-weighted stats and inverse CDF (lowest x with cumulative w >= q*total).
def stats(values,weights,q):
    x=list(map(F,values));w=list(map(F,weights));q=F(q)
    if not x or len(x)!=len(w): raise ValueError('shape')
    if any(i<0 for i in w) or sum(w)==0:raise ValueError('weights')
    if not 0<=q<=1:raise ValueError('quantile-range')
    s=sum(w);mean=sum(a*b for a,b in zip(x,w))/s
    var=sum(b*(a-mean)**2 for a,b in zip(x,w))/s
    pairs=sorted((a,b) for a,b in zip(x,w) if b>0)
    threshold=q*s
    k=next(a for (a,b),c in zip(pairs,accumulate(b for a,b in pairs)) if c>=threshold)
    return tuple(map(str,(mean,var,k)))
def expanded_reference(values,weights,q):
    # Independent replication oracle only for bounded nonnegative integer frequency weights.
    rows=sorted(F(v) for v,w in zip(values,weights) for _ in range(int(w)))
    if not rows: raise ValueError()
    n=len(rows); mu=sum(rows)/n;variance=sum(x*x for x in rows)/n-mu*mu
    threshold=F(q)*n
    index=max(0,(threshold.numerator+threshold.denominator-1)//threshold.denominator-1)
    return tuple(map(str,(mu,variance,rows[index])))
cases=[]
for i,(x,w,q,expect) in enumerate([
 ([1,3],[1,1],'1/2',('2','1','1')),([1,3],[1,1],'1',('2','1','3')),
 ([1,3],[1,3],'1/2',('5/2','3/4','3')),
 ([9,1,1],[0,2,3],'0',('1','0','1')),
 ([-2,2],[3,1],'3/4',('-1','3','-2')),
 ([0,10],[9,1],'9/10',('1','9','0')),
 ([0,10],[9,1],'91/100',('1','9','10')),
 ([1000000000000,999999999999],[1,1],'1/2',('1999999999999/2','1/4','999999999999')),
 ([0,0,4],[1,2,1],'3/4',('1','3','0')),
 ([2,3],[100,0],'1',('2','0','2')),
 ([1,5],[3,1],'1/4',('2','3','1')),
 ([1,5],[3,1],'4/5',('2','3','5'))]):
    actual=stats(x,w,q);independent=expanded_reference(x,w,q);cases.append(dict(caseId=f'S05-{i}',values=x,weights=w,quantile=q,expected=expect,actual=actual,replicationOracle=independent,result='PASS' if expect==actual==independent else 'FAIL'))
for x,w,q,expected in [([1],[0],'1/2','weights'),([1,2],[1,-1],'1/2','weights'),([1,2],[1],'1/2','shape'),([1],[1],'11/10','quantile-range'),([],[],'1/2','shape')]:
    try: actual=str(stats(x,w,q))
    except ValueError as e:actual=str(e)
    cases.append(dict(caseId=f'S05-{len(cases)}',values=x,weights=w,quantile=q,expectedRefusal=expected,actual=actual,result='REFUSED_AS_EXPECTED' if actual==expected else 'FAIL'))
assert stats([1,3],[1,3],'1/2')[0]!='2' # wrong unweighted mean
assert stats([1,3],[1,1],'1/2')[1]!='2' # wrong sample denominator
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',scope='standalone frequency-weight oracle, no Pocket target invoked',python=platform.python_version(),quantileConvention='inverse cumulative weight; q=0 returns min positive-weight sample; q=1 max',passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),negativeControlsDetected=True,cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
