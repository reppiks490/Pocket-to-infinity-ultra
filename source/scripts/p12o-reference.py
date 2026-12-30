"""Independent NumPy/SciPy oracle; dependency-free runtime remains unchanged."""
import json,sys,math,random
from pathlib import Path
import numpy as np
from scipy import stats
sys.path.insert(0,'execution-bridge')
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError('network forbidden')))
rng=random.Random(12016);valid=[];invalid=[]
def oracle(r,a):
 if r=='stats.fisher_combined_p':
  p=a['p_values'];z=stats.combine_pvalues(p,method='fisher');return dict(statistic=float(z.statistic),df=2*len(p),combined_p=float(z.pvalue),studies=len(p))
 x=np.asarray(a['effects']);s=np.asarray(a['standard_errors']);tau=a.get('tau_squared',0);w=1/(s*s+tau);mu=float(np.average(x,weights=w));se=float(np.sqrt(1/np.sum(w)));n=len(x)
 if r=='stats.meta_heterogeneity':
  centered=x-x[0];q=float(np.dot(w,(centered-np.average(centered,weights=w))**2));c=float(w.sum()-np.dot(w,w)/w.sum());df=n-1;return dict(q=q,df=df,i_squared=max(0,1-df/q) if q else 0,tau_squared=max(0,(q-df)/c),studies=n)
 z=float(stats.norm.ppf((1+a['confidence_percent']/100)/2));return dict(estimate=mu,standard_error=se,ci_low=mu-z*se,ci_high=mu+z*se,confidence_percent=a['confidence_percent'],studies=n,tau_squared=tau)
def add(r,a):
 expected=oracle(r,a);actual=e.run(r,a,'execute');assert actual['status']=='EXECUTED',actual
 for k,v in expected.items():assert math.isclose(actual['result'][k],v,rel_tol=2e-9,abs_tol=0 if k=="combined_p" else 1e-11),(r,a,k,actual['result'][k],v)
 valid.append(dict(route=r,args=a,expected={**expected,'assumption':actual['result']['assumption']},python_result=actual['result']))
for i in range(40):
 n=rng.randint(2,20);x=[rng.uniform(-4,5) for _ in range(n)];s=[10**rng.uniform(-1,1) for _ in x];base=dict(effects=x,standard_errors=s);c=[90,95,99][i%3]
 add('stats.meta_heterogeneity',base);add('stats.meta_fixed_effect',{**base,'confidence_percent':c});add('stats.meta_random_effect',{**base,'tau_squared':rng.uniform(0,3),'confidence_percent':c});add('stats.fisher_combined_p',{'p_values':[10**rng.uniform(-11,0) for _ in x]})
for x,s in (([1,1],[.1,.2]),([.1,.2],[1,1]),([1e9,1e9+1,1e9-1],[.5,.5,.5]),([1e12-2,1e12-1,1e12],[.123,.456,.789])):
 b=dict(effects=x,standard_errors=s);add('stats.meta_heterogeneity',b);add('stats.meta_fixed_effect',{**b,'confidence_percent':95});add('stats.meta_random_effect',{**b,'tau_squared':0,'confidence_percent':90})
for p in ([1,1],[1e-12]*24,[.1,.9],[.5]*24):add('stats.fisher_combined_p',dict(p_values=p))
for r,a in [('stats.meta_heterogeneity',dict(effects=[1],standard_errors=[1])),('stats.meta_heterogeneity',dict(effects=[1,2],standard_errors=[0,.1])),('stats.meta_fixed_effect',dict(effects=[1,2],standard_errors=[.1],confidence_percent=95)),('stats.meta_fixed_effect',dict(effects=[1,2],standard_errors=[.1,.2],confidence_percent=True)),('stats.meta_random_effect',dict(effects=[1,2],standard_errors=[.1,.2],tau_squared=-1,confidence_percent=95)),('stats.meta_random_effect',dict(effects=[1,2],standard_errors=[.1,.2],tau_squared=0,confidence_percent=98)),('stats.fisher_combined_p',dict(p_values=[0,.1])),('stats.fisher_combined_p',dict(p_values=[.1]*25)),('stats.fisher_combined_p',dict(p_values=[True,.2])),('stats.fisher_combined_p',dict(p_values=[.1,1.01]))]:
 assert e.run(r,a,'plan')['status']=='REFUSED';invalid.append(dict(route=r,args=a))
b=dict(effects=[.2,.5,.8,1.2],standard_errors=[.1,.2,.15,.4]);steps=[dict(id='heterogeneity',route='stats.meta_heterogeneity',arguments=b),dict(id='fixed',route='stats.meta_fixed_effect',arguments={**b,'confidence_percent':95}),dict(id='random',route='stats.meta_random_effect',arguments={**b,'tau_squared':{'$ref':'heterogeneity','path':'/tau_squared'},'confidence_percent':95}),dict(id='combined',route='stats.fisher_combined_p',arguments={'p_values':[.05,.02,.4,.6]})];wf=run_workflow(e,steps,'execute');assert wf['status']=='WORKFLOW_EXECUTED',wf
print('Independent statistical oracle',len(valid),'positive',len(invalid),'negative; workflow',len(wf['steps']))
Path('p12o-references.json').write_text(json.dumps(dict(valid=valid,invalid=invalid,workflow=dict(steps=steps,python_result=wf)),indent=2)+'\n')
