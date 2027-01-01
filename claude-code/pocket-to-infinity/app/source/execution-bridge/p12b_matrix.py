"""Deterministic independent reference stress matrix; SciPy/NumPy development only."""
import numpy as np
from scipy import stats
import json
from pathlib import Path
rng=np.random.default_rng(924823);rows=[]
def add(route,args,expected):
 rows.append(dict(route=route,args=args,expected=expected))
for k in range(16):
 n=3+k; m=2+k%7
 x=rng.integers(-20,20,n).tolist(); y=rng.integers(-15,15,m).tolist();u=float(stats.mannwhitneyu(x,y).statistic);p=u/(n*m);add('stats.mann_whitney',dict(x=x,y=y),dict(u=u,probability=p,cliff_delta=2*p-1))
 t=stats.ttest_ind(x,y,equal_var=False);add('stats.welch_t',dict(x=x,y=y),dict(t=float(t.statistic),df=float(t.df)))
 y=rng.integers(-10,10,n).tolist();t=stats.ttest_rel(x,y);add('stats.paired_t',dict(x=x,y=y),dict(t=float(t.statistic),df=int(t.df)))
 c=rng.integers(1,50,4).tolist();r=stats.fisher_exact([c[:2],c[2:]]);add('stats.fisher_exact',dict(counts=c),dict(p_value=float(r.pvalue),odds_ratio=float(r.statistic)))
 v=rng.normal(size=12+k).tolist();z=np.array(v)-np.mean(v);lag=1+k%8;ac=np.correlate(z,z,'full')[len(v):len(v)+lag]/np.dot(z,z);q=len(v)*(len(v)+2)*np.sum(ac**2/(len(v)-np.arange(1,lag+1)));add('stats.ljung_box',dict(values=v,lags=lag),dict(q=float(q),acf=ac.tolist(),lags=lag))
 a=np.array(x);p=np.array(y);q=(k+1)/17;d=a-p;add('forecast.pinball',dict(actual=x,predicted=y,quantile=q),dict(loss=float(np.maximum(q*d,(q-1)*d).mean()),coverage=float((a<=p).mean()),count=n))
 z=np.array(v);o=float(rng.normal());err=float(np.mean(abs(z-o)));spread=float(np.mean(abs(z[:,None]-z[None,:]))/2);add('forecast.ensemble_crps',dict(values=v,observation=o),dict(crps=err-spread,observation_error=err,spread_term=spread,members=len(v)))
 period=2+k%4;m=period+2;h=1+k%4;errs=np.array([np.array(v[t:t+h])-np.resize(np.array(v[t-period:t]),h) for t in range(m,len(v)-h+1)]);add('forecast.rolling_seasonal',dict(values=v,period=period,min_train=m,horizon=h),dict(origins=len(errs),mae=np.mean(abs(errs),axis=0).tolist(),rmse=np.sqrt(np.mean(errs**2,axis=0)).tolist()))
for c in ([0,5,6,0],[2500]*4,[4999,1,1,4999]):
 r=stats.fisher_exact([c[:2],c[2:]]);add('stats.fisher_exact',dict(counts=c),dict(p_value=float(r.pvalue),odds_ratio=float(r.statistic) if np.isfinite(r.statistic) else None))
Path('p12b-matrix.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n');print(len(rows),'reference matrix cases')
