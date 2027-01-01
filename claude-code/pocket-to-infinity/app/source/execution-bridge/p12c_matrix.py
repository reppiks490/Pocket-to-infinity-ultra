"""Deterministic independent numerical references, development-only."""
import json,numpy as np
from scipy import stats
from pathlib import Path
rng=np.random.default_rng(92831);rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
for k in range(12):
 n=8+k; y=np.r_[0,1,rng.integers(0,2,n-2)];s=rng.integers(1,10,n)/10;pos=int(sum(y));neg=n-pos
 u=stats.mannwhitneyu(s[y==1],s[y==0]).statistic
 args=dict(actual=y.tolist(),predicted=s.tolist());add('stats.roc_auc',args,dict(auc=float(u/(pos*neg)),positives=pos,negatives=neg))
 th=np.unique(s)[::-1];tp=np.array([sum(y[s>=t]) for t in th]);fp=np.array([sum(1-y[s>=t]) for t in th]);rec=tp/pos;ap=np.sum(np.diff(np.r_[0,rec])*tp/(tp+fp))
 add('stats.average_precision',args,dict(average_precision=float(ap),positives=pos,thresholds=len(th)))
 add('stats.binary_log_loss',args,dict(log_loss=float(-np.mean(np.log(np.where(y==1,s,1-s)))),count=n))
 al=float(rng.uniform(.05,8));be=float(rng.uniform(.05,8));n=20+k;m=12+k;succ=int(rng.integers(0,n+1));pa=al+succ;pb=be+n-succ
 add('stats.beta_binomial',dict(alpha=al,beta=be,trials=n,successes=succ,future_trials=m),dict(posterior_alpha=pa,posterior_beta=pb,posterior_mean=pa/(pa+pb),posterior_variance=pa*pb/((pa+pb)**2*(pa+pb+1)),predictive_pmf=stats.betabinom.pmf(np.arange(m+1),m,pa,pb).tolist()))
 x=rng.normal(size=6+k).tolist();z=rng.normal(size=4+k).tolist()
 add('stats.ks_distance',dict(x=x,y=z),dict(distance=float(stats.ks_2samp(x,z,method='asymp').statistic),count_x=len(x),count_y=len(z)))
 f=stats.levene(x,z,center='median');add('stats.brown_forsythe',dict(x=x,y=z),dict(f=float(f.statistic),df_num=1,df_den=len(x)+len(z)-2))
 p=rng.uniform(size=10+k).tolist();p[0]=p[1];p[2]=0;add('stats.bh_adjust',dict(values=p),dict(adjusted=stats.false_discovery_control(p,method='bh').tolist(),count=len(p)))
 v=rng.normal(size=12+k).tolist();m=2+k%4;h=1+k%4;errs=np.array([np.array(v[t:t+h])-(v[t-1]+np.arange(1,h+1)*(v[t-1]-v[0])/(t-1)) for t in range(m,len(v)-h+1)])
 add('forecast.rolling_drift',dict(values=v,min_train=m,horizon=h),dict(origins=len(errs),mae=np.mean(abs(errs),axis=0).tolist(),rmse=np.sqrt(np.mean(errs**2,axis=0)).tolist()))
 a=rng.normal(size=4+k);p=rng.normal(size=4+k);period=1+k%4;scale=np.mean((np.array(v[period:])-np.array(v[:-period]))**2);mse=np.mean((a-p)**2)
 add('forecast.rmsse',dict(values=v,actual=a.tolist(),predicted=p.tolist(),period=period),dict(rmsse=float(np.sqrt(mse/scale)),mse=float(mse),scale=float(scale)))
add('stats.roc_auc',dict(actual=[0,1,0,1],predicted=[5,5,5,5]),dict(auc=.5,positives=2,negatives=2))
add('stats.average_precision',dict(actual=[0,1,0,1],predicted=[5,5,5,5]),dict(average_precision=.5,positives=2,thresholds=1))
add('stats.binary_log_loss',dict(actual=[0,1],predicted=[0,1]),dict(log_loss=0.,count=2))
for al,be,n,k,m in [(1e-3,1e-3,0,0,256),(10000,1e-3,10000,0,256),(1,1,0,0,0)]:
 pa=al+k;pb=be+n-k;pmf=stats.betabinom.pmf(np.arange(m+1),m,pa,pb);add('stats.beta_binomial',dict(alpha=al,beta=be,trials=n,successes=k,future_trials=m),dict(posterior_alpha=pa,posterior_beta=pb,posterior_mean=pa/(pa+pb),posterior_variance=pa*pb/((pa+pb)**2*(pa+pb+1)),predictive_pmf=pmf.tolist()))
Path('p12c-matrix.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n');print(len(rows),'independent varied/edge cases')
