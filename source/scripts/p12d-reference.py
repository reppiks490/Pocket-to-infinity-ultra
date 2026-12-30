import sys,json,math,pathlib
import numpy as np
from scipy.stats import binomtest,friedmanchisquare,rankdata,chi2_contingency
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(1204);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def bootstrap(v,b,reps,seed,alpha):
 n=len(v);starts=(n+b-1)//b
 state=seed;idx=[]
 for i in range(reps*starts):
  state=(state*1664525+1013904223)%2**32;idx.append(state*n//2**32)
 ind=(np.array(idx).reshape(reps,starts,1)+np.arange(b))%n;samples=np.array(v)[ind.reshape(reps,-1)[:,:n]]
 means=samples.mean(axis=1)
 return dict(mean=float(np.mean(v)),lower=float(np.quantile(means,alpha/2)),upper=float(np.quantile(means,1-alpha/2)),replicates=reps,block_length=b)
for n in range(3,18):
 x=rng.normal(size=n);leave=np.array([np.var(np.delete(x,i),ddof=1) for i in range(n)]);est=float(np.var(x,ddof=1));m=leave.mean()
 add('stats.jackknife_variance',{'values':x.tolist()},{'variance':est,'bias_estimate':float((n-1)*(m-est)),'standard_error':float(np.sqrt((n-1)/n*np.sum((leave-m)**2)))})
 b=min(n,n%4+1);v=rng.integers(-4,10,n).tolist();seed=n*37
 add('stats.block_bootstrap_mean_ci',{'values':v,'block_length':b,'replicates':100,'seed':seed,'alpha':.1},bootstrap(v,b,100,seed,.1))
 for r,limit in [('stats.sign_test',5),('stats.mcnemar_exact',2)]:
  x=rng.integers(0,limit,n);y=rng.integers(0,limit,n);pos=int(np.sum(x>y));neg=int(np.sum(x<y));p=binomtest(pos,pos+neg).pvalue if pos+neg else 1.
  add(r,{'x':x.tolist(),'y':y.tolist()},{'positive':pos,'negative':neg,'ties':n-pos-neg,'p_value':p})
 k=3+n%4;m=rng.integers(0,8,(n,k));r=friedmanchisquare(*m.T).statistic
 add('stats.friedman',{'blocks':m.tolist()},{'statistic':float(r),'df':k-1,'blocks':n,'rank_sums':rankdata(m,axis=1).sum(axis=0).tolist()})
 m=rng.integers(1,40,(k,2+n%3));q,p,df,expected=chi2_contingency(m,correction=False);total=int(m.sum())
 add('stats.cramers_v',{'counts':m.tolist()},{'v':math.sqrt(q/(total*min(m.shape[0]-1,m.shape[1]-1))),'chi_square':float(q),'df':int(df),'total':total})
 v=rng.uniform(0,1,n);order=np.argsort(v,kind='stable');out=np.empty(n);out[order]=np.minimum(1,np.maximum.accumulate(v[order]*np.arange(n,0,-1)))
 add('stats.holm_adjust',{'values':v.tolist()},{'adjusted':out.tolist(),'count':n})
 y=rng.normal(size=n);lo=rng.normal(size=n)-1;hi=lo+rng.uniform(0,3,n);below=int(np.sum(y<lo));above=int(np.sum(y>hi))
 add('forecast.interval_coverage',{'actual':y.tolist(),'lower':lo.tolist(),'upper':hi.tolist()},{'coverage':float(np.mean((y>=lo)&(y<=hi))),'below':below,'above':above,'count':n,'mean_width':float(np.mean(hi-lo))})
 p=rng.integers(-2,3,n);y=rng.integers(-2,3,n);q=.8
 add('forecast.quantile_calibration',{'actual':y.tolist(),'predicted':p.tolist(),'quantile':q},{'empirical_below':float(np.mean(y<p)),'empirical_at_or_below':float(np.mean(y<=p)),'count':n,'target_quantile':q,'calibration_gap':float(np.mean(y<=p)-q)})
 x=rng.uniform(0,10,n);y=rng.uniform(0,10,n);lag=min(n-1,3);d=x-y;m=d.mean();z=d-m;idx=np.arange(n);delta=np.abs(idx[:,None]-idx[None,:]);w=np.maximum(0,1-delta/(lag+1));var=float(z@w@z/n);se=math.sqrt(var/n)
 add('forecast.loss_difference_hac',{'loss_a':x.tolist(),'loss_b':y.tolist(),'lag':lag},{'mean_difference':float(m),'long_run_variance':var,'standard_error':se,'standardized_difference':float(m/se),'lag':lag,'count':n})
# Max-bound sample, resampling and exact small/large cases
v=list(range(256));add('stats.block_bootstrap_mean_ci',{'values':v,'block_length':64,'replicates':2000,'seed':4294967295,'alpha':.05},bootstrap(v,64,2000,4294967295,.05))
add('stats.sign_test',{'x':[1]*256,'y':[0]*256},{'positive':256,'negative':0,'ties':0,'p_value':2**(-255)})
add('stats.mcnemar_exact',{'x':[0]*256,'y':[0]*256},{'positive':0,'negative':0,'ties':256,'p_value':1})
add('forecast.quantile_calibration',{'actual':[1]*256,'predicted':[1]*256,'quantile':.5},{'empirical_below':0,'empirical_at_or_below':1,'count':256,'target_quantile':.5,'calibration_gap':.5})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-10:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]+[
dict(route='stats.jackknife_variance',args={'values':[1,True,3]}),
dict(route='stats.block_bootstrap_mean_ci',args={'values':[1,2],'block_length':1,'replicates':2001,'seed':0,'alpha':.1}),
dict(route='stats.cramers_v',args={'counts':[[1,1],[1,1.5]]}),
dict(route='stats.friedman',args={'blocks':[[1,2,3],[1,2]]}),
dict(route='forecast.interval_coverage',args={'actual':[1,2],'lower':[0],'upper':[3]}),
dict(route='forecast.loss_difference_hac',args={'loss_a':[1,2,3],'loss_b':[0,0,0],'lag':3}),
dict(route='stats.holm_adjust',args={'values':[.1]*257}),
]
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p12d-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
