"""Independent reference calculations using finite sums and SciPy on synthetic numbers."""
import json, math, random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from w82_inference_entry import checked
from scipy import stats
from scipy.special import comb
import numpy as np
r=random.Random(20261230); cases=[];checks=0
def near(a,b):
    global checks
    if isinstance(a,(int,float)) and type(a) is not bool and isinstance(b,(int,float)) and type(b) is not bool:
        assert math.isclose(a,b,abs_tol=1e-12,rel_tol=1e-9),(a,b)
        checks+=1
    elif isinstance(a,list) and isinstance(b,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):near(x,y)
    else:assert a==b,(a,b);checks+=1
def add(name,args,expected):
    try:
        result=checked('infer.'+name,args)
        assert set(result)==set(expected),(name,set(result),set(expected))
        for k,v in expected.items():near(result[k],v)
    except Exception as e:raise AssertionError((name,args,expected)) from e
    cases.append(dict(route='infer.'+name,arguments=args,status='EXECUTED',result=result))
for i in range(100):
    n=r.randrange(5,70);vals=[r.uniform(-9,14) for _ in range(n)];null=r.uniform(-3,4);conf=r.choice([.8,.9,.95,.99])
    m=float(np.mean(vals));se=float(stats.sem(vals));df=n-1;t=(m-null)/se;w=float(stats.t.ppf((1+conf)/2,df))*se
    add('mean_interval',dict(values=vals,null_mean=null,confidence=conf),dict(mean=m,standard_error=se,df=df,t=t,p_value=2*float(stats.t.sf(abs(t),df)),lower=m-w,upper=m+w))
    sa,sb=[r.randrange(10,1000) for _ in range(2)];ca=r.randrange(1,sa);cb=r.randrange(1,sb);a=ca/sa;b=cb/sb;pooled=(ca+cb)/(sa+sb);zz=(a-b)/math.sqrt(pooled*(1-pooled)*(1/sa+1/sb))
    add('pooled_proportions',dict(count_a=ca,size_a=sa,count_b=cb,size_b=sb),dict(rate_a=a,rate_b=b,difference=a-b,pooled=pooled,z=zz,p_value=2*float(stats.norm.sf(abs(zz))),small_counts=min(sa,sb)*min(pooled,1-pooled)<5))
    n=r.randrange(1,100);k=r.randrange(n+1);p=r.choice([.1,.2,.25,.4,.5,.75,.9]);mass=float(stats.binom.pmf(k,n,p));probs=stats.binom.pmf(np.arange(n+1),n,p);included=int(np.sum(probs<=mass*(1+1e-9)))
    add('binomial_exact',dict(trials=n,successes=k,null_probability=p),dict(p_value=float(stats.binomtest(k,n,p).pvalue),null_mass=mass,included_outcomes=included,observed_rate=k/n))
    ev=r.choice([0,1,2,12,99,500,3000,24000]);exp=r.uniform(.5,100);alpha=(1-conf)/2
    add('poisson_rate',dict(events=ev,exposure=exp,confidence=conf),dict(estimate=ev/exp,lower=float(stats.chi2.ppf(alpha,2*ev)/(2*exp)) if ev else 0,upper=float(stats.chi2.ppf(1-alpha,2*(ev+1))/(2*exp))))
    cnt=[r.randrange(1,50) for _ in range(3)];probs=[.2,.3,.5];expv=[sum(cnt)*p for p in probs];terms=[(a-b)**2/b for a,b in zip(cnt,expv)];fit=r.choice([0,1]);chi,pv=stats.chisquare(cnt,expv,ddof=fit)
    add('goodness_of_fit',dict(counts=cnt,expected_proportions=probs,fitted_parameters=fit),dict(statistic=float(chi),df=2-fit,p_value=float(pv),expected=expv,contributions=terms,small_expected=sum(x<5 for x in expv)))
    table=[[r.randrange(1,40) for _ in range(3)] for _ in range(2)];chi,pv,df,expected=stats.chi2_contingency(table,correction=False);ar=np.array(table);total=int(ar.sum());resid=(ar-expected)/np.sqrt(expected*(1-ar.sum(1)[:,None]/total)*(1-ar.sum(0)[None,:]/total))
    add('independence',dict(table=table),dict(statistic=float(chi),df=int(df),p_value=float(pv),expected=expected.tolist(),adjusted_residuals=resid.tolist(),sparse=bool((expected<1).any() or (expected<5).sum()>.2*expected.size),total=total))
    vals=[r.uniform(-7,8) for _ in range(r.randrange(4,100))];jb=stats.jarque_bera(vals)
    add('jarque_bera',dict(values=vals),dict(skew=float(stats.skew(vals)),excess_kurtosis=float(stats.kurtosis(vals)),statistic=float(jb.statistic),asymptotic_p=float(jb.pvalue),small_sample=True))
    resid=[r.randrange(-100,101) for _ in range(r.randrange(2,100))];den=sum(x*x for x in resid);num=sum((y-x)**2 for x,y in zip(resid,resid[1:]))
    add('durbin_watson',dict(residuals=resid),dict(statistic=num/den,numerator=num,denominator=den))
    n=r.randrange(12,150);vals=[r.uniform(-10,10) for _ in range(n)];ordering=sorted(vals);rank=max(k for k in range(1,n//2+1) if 1-2*stats.binom.cdf(k-1,n,.5)>=conf);coverage=float(1-2*stats.binom.cdf(rank-1,n,.5))
    add('order_interval',dict(values=vals,confidence=conf),dict(lower=ordering[rank-1],upper=ordering[n-rank],coverage=coverage,lower_rank=rank,upper_rank=n-rank+1))
# Valid-shape invalid relationships and degenerate samples; exposure also exercises its bound.
from pocket_executor import Refused
bad=[
('mean_interval',{'values':[3,3,3],'null_mean':3,'confidence':.95}),
('pooled_proportions',{'count_a':11,'size_a':10,'count_b':2,'size_b':10}),
('binomial_exact',{'trials':10,'successes':11,'null_probability':.5}),
('poisson_rate',{'events':2,'exposure':0,'confidence':.95}),
('goodness_of_fit',{'counts':[4,5,6],'expected_proportions':[.2,.2,.2],'fitted_parameters':0}),
('independence',{'table':[[3,4],[5,6,7]]}),
('jarque_bera',{'values':[6,6,6,6]}),
('durbin_watson',{'residuals':[0,0]}),
('order_interval',{'values':[1,2],'confidence':.95}),
]
for name,args in bad:
    try:checked('infer.'+name,args)
    except Refused:cases.append(dict(route='infer.'+name,arguments=args,status='REFUSED',result=None))
    else:raise AssertionError(('unexpected domain acceptance',name,args))

Path(sys.argv[1]).write_text(json.dumps(cases,allow_nan=False))
print('independent positives',len(cases)-len(bad),'domain refusals',len(bad),'scalar checks',checks)
