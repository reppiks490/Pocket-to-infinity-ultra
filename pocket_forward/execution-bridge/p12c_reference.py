"""Independent NumPy/SciPy references for P12c; development-only dependencies."""
import numpy as np
from scipy import stats
import json
from pathlib import Path
rows=[]
def add(n,d,a,e,b):rows.append(dict(route=n,description=d,args=a,expected=e,invalid=b))
labels=[0,1,0,1,1,0];scores=[.1,.7,.5,.5,.9,.8];y=np.array(labels);s=np.array(scores);u=stats.mannwhitneyu(s[y==1],s[y==0]).statistic
add('stats.roc_auc','Binary ROC AUC, pair-order probability with half credit for ties; both classes required.',dict(actual=labels,predicted=scores),dict(auc=float(u/(sum(y)*sum(y==0))),positives=int(sum(y)),negatives=int(sum(y==0))),dict(actual=[1,1],predicted=[.2,.8]))
th=np.unique(s)[::-1];tp=np.array([sum(y[s>=t]) for t in th]);fp=np.array([sum(1-y[s>=t]) for t in th]);rec=tp/sum(y);ap=np.sum(np.diff(np.r_[0,rec])*tp/(tp+fp))
add('stats.average_precision','Binary average precision; tie groups processed together; no positive labels is undefined.',dict(actual=labels,predicted=scores),dict(average_precision=float(ap),positives=int(sum(y)),thresholds=len(th)),dict(actual=[0,0],predicted=[.2,.8]))
loss=-np.mean(np.log(np.where(y==1,s,1-s)))
add('stats.binary_log_loss','Mean natural-log binary predictive loss; no hidden clipping, impossible observed events refused.',dict(actual=labels,predicted=scores),dict(log_loss=float(loss),count=len(y)),dict(actual=[1],predicted=[0]))
alpha,beta,n,k,m=2.,3.,12,7,8;pa=alpha+k;pb=beta+n-k;pmf=stats.betabinom.pmf(np.arange(m+1),m,pa,pb)
add('stats.beta_binomial','Beta-binomial conjugate posterior and exact finite-horizon predictive mass; IID exchangeable Bernoulli trials conditional on p.',dict(alpha=alpha,beta=beta,trials=n,successes=k,future_trials=m),dict(posterior_alpha=pa,posterior_beta=pb,posterior_mean=pa/(pa+pb),posterior_variance=pa*pb/((pa+pb)**2*(pa+pb+1)),predictive_pmf=pmf.tolist()),dict(alpha=alpha,beta=beta,trials=1,successes=2,future_trials=1))
x=[1,2,2,3,5];z=[2,4,6,7]
add('stats.ks_distance','Two-sample empirical Kolmogorov-Smirnov distance; tied observations allowed, no p-value.',dict(x=x,y=z),dict(distance=float(stats.ks_2samp(x,z).statistic),count_x=len(x),count_y=len(z)),dict(x=[],y=z))
r=stats.levene(x,z,center='median')
add('stats.brown_forsythe','Median-centered Levene/Brown-Forsythe two-group F statistic, independent observations; no p-value.',dict(x=x,y=z),dict(f=float(r.statistic),df_num=1,df_den=len(x)+len(z)-2),dict(x=[2,2],y=[3,3]))
p=[.03,.002,.9,.03,.08,0]
add('stats.bh_adjust','Benjamini-Hochberg adjusted p-values; FDR control requires independence or suitable positive dependence.',dict(values=p),dict(adjusted=stats.false_discovery_control(p,method='bh').tolist(),count=len(p)),dict(values=[-.1,.02]))
v=[1,2,5,6,9,11,15,19,20];m=3;h=2;err=[]
for t in range(m,len(v)-h+1):
 f=v[t-1]+np.arange(1,h+1)*(v[t-1]-v[0])/(t-1);err.append(np.array(v[t:t+h])-f)
e=np.array(err)
add('forecast.rolling_drift','Causal rolling-origin drift baseline; slope from first and last training points only, per-horizon error.',dict(values=v,min_train=m,horizon=h),dict(origins=len(e),mae=np.mean(abs(e),axis=0).tolist(),rmse=np.sqrt(np.mean(e**2,axis=0)).tolist()),dict(values=[1,2,3],min_train=3,horizon=1))
v=[1,3,2,6,8];a=[9,10];p=[8,12];period=2;scale=np.mean((np.array(v[period:])-np.array(v[:-period]))**2);mse=np.mean((np.array(a)-np.array(p))**2)
add('forecast.rmsse','Root mean squared scaled error with training-only seasonal-naive squared error denominator; refuses zero scale.',dict(values=v,actual=a,predicted=p,period=period),dict(rmsse=float(np.sqrt(mse/scale)),mse=float(mse),scale=float(scale)),dict(values=[1,1,1],actual=[2],predicted=[1],period=1))
Path('p12c-reference.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n');print('NumPy',np.__version__,'SciPy',__import__('scipy').__version__,len(rows),'references')
