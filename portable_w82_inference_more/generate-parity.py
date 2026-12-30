"""Independent reference checks for nine anonymous educational statistics contracts."""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from w82_inference_more_entry import checked
from pocket_executor import Refused
from scipy import stats
import numpy as np
r=random.Random(20261231);cases=[];checks=0
def near(a,b):
    global checks
    if isinstance(a,(int,float)) and type(a) is not bool and isinstance(b,(int,float)) and type(b) is not bool:
        assert math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-12),(a,b);checks+=1
    elif isinstance(a,list) and isinstance(b,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):near(x,y)
    elif isinstance(a,dict) and isinstance(b,dict):
        assert set(a)==set(b)
        for k in a:near(a[k],b[k])
    else:assert a==b,(a,b);checks+=1
def add(name,args,expected):
    try:
        result=checked('infer.'+name,args);near(result,expected)
    except Exception as e:raise AssertionError((name,args,expected)) from e
    cases.append(dict(route='infer.'+name,arguments=args,status='EXECUTED',result=result))
for _ in range(100):
    x=[r.uniform(-8,9) for i in range(r.randrange(4,65))];y=[r.uniform(-3,5) for i in range(r.randrange(4,65))];conf=r.choice([.8,.9,.95,.99]);alpha=(1-conf)/2;margin=r.uniform(.1,5)
    nx=len(x);ny=len(y);vx=float(np.var(x,ddof=1));vy=float(np.var(y,ddof=1));av=vx/nx;bv=vy/ny;se=math.sqrt(av+bv);df=(av+bv)**2/(av**2/(nx-1)+bv**2/(ny-1));delta=float(np.mean(x)-np.mean(y));half=float(stats.t.ppf(1-alpha,df))*se;p=max(float(stats.t.sf((delta+margin)/se,df)),float(stats.t.cdf((delta-margin)/se,df)))
    add('difference_interval',dict(x=x,y=y,confidence=conf,margin=margin),dict(difference=delta,df=df,standard_error=se,lower=delta-half,upper=delta+half,equivalence_p=p,equivalent=p<1-conf,estimates=[dict(label='X minus Y',low=delta-half,estimate=delta,high=delta+half)]))
    lower=(nx-1)*vx/float(stats.chi2.ppf(1-alpha,nx-1));upper=(nx-1)*vx/float(stats.chi2.ppf(alpha,nx-1))
    add('variance_interval',dict(values=x,confidence=conf),dict(variance=vx,lower=lower,upper=upper,sd=math.sqrt(vx),sd_lower=math.sqrt(lower),sd_upper=math.sqrt(upper)))
    ratio=vx/vy;lo=ratio/float(stats.f.ppf(1-alpha,nx-1,ny-1));hi=ratio/float(stats.f.ppf(alpha,nx-1,ny-1));pv=2*min(float(stats.f.cdf(ratio,nx-1,ny-1)),float(stats.f.sf(ratio,nx-1,ny-1)))
    add('variance_ratio',dict(x=x,y=y,confidence=conf),dict(ratio=ratio,lower=lo,upper=hi,p_value=pv))
    y=[.8*u+r.uniform(-6,6) for u in x];pr=stats.pearsonr(x,y);ci=pr.confidence_interval(confidence_level=conf)
    add('pearson_interval',dict(x=x,y=y,confidence=conf),dict(r=float(pr.statistic),lower=float(ci.low),upper=float(ci.high),p_value=float(pr.pvalue),n=nx))
    at=[min(x)-1,(min(x)+max(x))/2,max(x)+1];X=np.column_stack([np.ones(nx),x]);b=np.linalg.lstsq(X,y,rcond=None)[0];fitted=X@b;sigma=float(np.sqrt(np.sum((fitted-y)**2)/(nx-2)));P=np.column_stack([np.ones(len(at)),at]);pred=P@b;lev=np.diag(P@np.linalg.inv(X.T@X)@P.T);q=float(stats.t.ppf(1-alpha,nx-2));hm=q*sigma*np.sqrt(lev);hp=q*sigma*np.sqrt(1+lev)
    add('regression_bands',dict(x=x,y=y,at=at,confidence=conf),dict(slope=float(b[1]),intercept=float(b[0]),sigma=sigma,fitted=fitted.tolist(),predictions=pred.tolist(),mean_intervals=np.column_stack([pred-hm,pred+hm]).tolist(),prediction_intervals=np.column_stack([pred-hp,pred+hp]).tolist(),extrapolated=[0,2]))
    diff=r.uniform(.1,3);sd=r.uniform(.5,4);sig=r.choice([.01,.05,.1]);power=r.choice([.75,.8,.9,.95]);attr=r.choice([0,.05,.1,.2]);d=diff/sd;q=float(stats.norm.ppf(1-sig/2));z=float(stats.norm.ppf(power));n=max(2,math.ceil(2*((q+z)/d)**2));shift=d*math.sqrt(n/2)
    add('mean_power',dict(difference=diff,sd=sd,alpha=sig,power=power,attrition=attr),dict(standardized_effect=d,analyzed_per_group=n,enroll_per_group=math.ceil(n/(1-attr)),achieved_power=float(stats.norm.sf(q-shift)+stats.norm.cdf(-q-shift))))
    p=r.uniform(.1,.7);q=r.uniform(.15,.85)
    if abs(q-p)<.02:q=min(.95,p+.08)
    allocation=r.choice([.5,1,1.5,2,3]);pooled=(p+q*allocation)/(1+allocation);n=math.ceil(((float(stats.norm.ppf(1-sig/2))*math.sqrt(pooled*(1-pooled)*(1+1/allocation))+float(stats.norm.ppf(power))*math.sqrt(p*(1-p)+q*(1-q)/allocation))/(q-p))**2);m=math.ceil(n*allocation)
    add('experiment_size',dict(control_rate=p,treatment_rate=q,ratio=allocation,alpha=sig,power=power),dict(control_n=n,treatment_n=m,total=n+m,absolute_change=q-p,relative_change=(q-p)/p))
    k=r.randrange(3,16);eff=np.array([r.uniform(-3,6) for _ in range(k)]);ses=np.array([r.uniform(.2,3) for _ in range(k)]);tau=r.uniform(0,2);weights=1/(ses**2+tau);mean=float(np.average(eff,weights=weights));omit=[float(np.average(np.delete(eff,i),weights=np.delete(weights,i))) for i in range(k)];shifts=[a-mean for a in omit]
    add('study_influence',dict(effects=eff.tolist(),standard_errors=ses.tolist(),tau_squared=tau),dict(pooled=mean,omitted=omit,shifts=shifts,most_influential=max(range(k),key=lambda i:abs(shifts[i]))))
    labels=['Sample '+str(i+1) for i in range(k)];pse=math.sqrt(1/float(sum(weights)));z=float(stats.norm.ppf((1+conf)/2));est=[dict(label=l,estimate=float(e),low=float(e-z*s),high=float(e+z*s)) for l,e,s in zip(labels,eff,ses)]+[dict(label='Pooled',estimate=mean,low=mean-z*pse,high=mean+z*pse)]
    add('study_intervals',dict(labels=labels,effects=eff.tolist(),standard_errors=ses.tolist(),pooled=mean,pooled_se=pse,confidence=conf),dict(estimates=est,count=k+1))
bad=[
('difference_interval',dict(x=[1,1],y=[2,2],confidence=.95,margin=1)),
('variance_interval',dict(values=[1,1,1],confidence=.95)),
('variance_ratio',dict(x=[1,1],y=[1,2],confidence=.95)),
('pearson_interval',dict(x=[1,2,3,4],y=[2,4,6,8],confidence=.95)),
('regression_bands',dict(x=[1,1,1],y=[1,2,3],at=[2],confidence=.95)),
('mean_power',dict(difference=1e-12,sd=1e12,alpha=.05,power=.9,attrition=.1)),
('experiment_size',dict(control_rate=.3,treatment_rate=.3,ratio=1,alpha=.05,power=.8)),
('study_influence',dict(effects=[1,2,3],standard_errors=[1,2],tau_squared=0)),
('study_intervals',dict(labels=['A','B'],effects=[1,2,3],standard_errors=[1,2],pooled=1,pooled_se=0.5,confidence=.95))]
for name,args in bad:
    try:checked('infer.'+name,args)
    except Refused:cases.append(dict(route='infer.'+name,arguments=args,status='REFUSED',result=None))
    else:raise AssertionError(('unexpected acceptance',name))
Path(sys.argv[1]).write_text(json.dumps(cases,allow_nan=False))
print('independent positives',len(cases)-len(bad),'domain refusals',len(bad),'scalar checks',checks)
