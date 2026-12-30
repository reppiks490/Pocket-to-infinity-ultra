"""Independent reference generation, NumPy and SciPy optional development only."""
import numpy as np
from scipy import stats
import json
from pathlib import Path
cases=[]
def row(n,desc,a,e,invalid):cases.append(dict(route=n,description=desc,args=a,expected=e,invalid=invalid))
x=[1,2,2,5];y=[2,3,4];r=stats.mannwhitneyu(x,y,alternative='two-sided')
row('stats.mann_whitney','Mann-Whitney U and tie-adjusted probability of superiority; no p-value.',dict(x=x,y=y),dict(u=float(r.statistic),probability=float(r.statistic/12),cliff_delta=float(2*r.statistic/12-1)),dict(x=[],y=y))
x=[1,2,3,4,5];y=[10,11,12];r=stats.ttest_ind(x,y,equal_var=False)
row('stats.welch_t','Welch independent-sample t statistic and Satterthwaite degrees of freedom; no p-value; independent observations and finite sample variances.',dict(x=x,y=y),dict(t=float(r.statistic),df=float(r.df)),dict(x=[2,2],y=[2,2]))
x=[1,3,4,8];y=[0,2,1,4];r=stats.ttest_rel(x,y)
row('stats.paired_t','Paired-sample t statistic and degrees of freedom; paired independent differences; no p-value.',dict(x=x,y=y),dict(t=float(r.statistic),df=int(r.df)),dict(x=[1,2],y=[0,1]))
a=[1,9,11,3];r=stats.fisher_exact([a[:2],a[2:]],alternative='two-sided')
row('stats.fisher_exact','Two-sided Fisher exact test for bounded 2x2 counts, fixed margins under the null; null odds ratio when infinite or undefined.',dict(counts=a),dict(p_value=float(r.pvalue),odds_ratio=float(r.statistic)),dict(counts=[1,-1,2,3]))
v=[1,4,2,3,1,4,2,3];lag=3;z=np.array(v)-np.mean(v);acf=np.correlate(z,z,'full')[len(v):len(v)+lag]/np.dot(z,z);q=len(v)*(len(v)+2)*np.sum(acf**2/(len(v)-np.arange(1,lag+1)))
row('stats.ljung_box','Ljung-Box Q and sample autocorrelations; no p-value; equally spaced series, interpret with fitted model degrees of freedom.',dict(values=v,lags=lag),dict(q=float(q),acf=acf.tolist(),lags=lag),dict(values=[1,1,1],lags=1))
actual=[1,4,6];pred=[2,2,8];q=.75;err=np.array(actual)-np.array(pred);loss=np.maximum(q*err,(q-1)*err)
row('forecast.pinball','Mean pinball quantile forecast loss with asymmetric penalties; paired actual and forecast arrays.',dict(actual=actual,predicted=pred,quantile=q),dict(loss=float(np.mean(loss)),coverage=float(np.mean(np.array(actual)<=np.array(pred))),count=len(actual)),dict(actual=actual,predicted=pred,quantile=1))
ensemble=[1,2,4,5];obs=3;z=np.array(ensemble);a=float(np.mean(abs(z-obs)));b=float(np.mean(np.abs(z[:,None]-z[None,:]))/2)
row('forecast.ensemble_crps','Empirical ensemble continuous ranked probability score for one observation; equal member weights.',dict(values=ensemble,observation=obs),dict(crps=a-b,observation_error=a,spread_term=b,members=len(z)),dict(values=[],observation=obs))
v=[1,4,2,5,3,6,4,7,5,8];period=2;m=4;h=3;errs=[]
for t in range(m,len(v)-h+1):
 f=np.resize(np.array(v[t-period:t]),h);errs.append(np.array(v[t:t+h])-f)
errs=np.array(errs)
row('forecast.rolling_seasonal','Causal seasonal-naive rolling-origin errors; forecast repeats final training cycle, never future observations.',dict(values=v,period=period,min_train=m,horizon=h),dict(origins=len(errs),mae=np.mean(abs(errs),axis=0).tolist(),rmse=np.sqrt(np.mean(errs**2,axis=0)).tolist()),dict(values=v,period=5,min_train=4,horizon=3))
Path('p12b-reference.json').write_text(json.dumps(cases,indent=2)+'\n')
print('NumPy',np.__version__,'SciPy',__import__('scipy').__version__,len(cases),'independent references')
