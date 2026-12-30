"""Independent NumPy/SciPy comparison of paired agreement methods."""
import json,sys,math,random
from pathlib import Path
import numpy as np
from scipy import stats
sys.path.insert(0,'execution-bridge')
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(http=lambda *a: (_ for _ in ()).throw(AssertionError('network forbidden')))
rng=random.Random(12017);valid=[];invalid=[]
def oracle(r,a):
 x=np.asarray(a['reference'],dtype=float);y=np.asarray(a['comparison'],dtype=float);d=y-x;n=len(x)
 if r=='stats.bland_altman':
  mean=float(d.mean());scale=max(abs(d-mean));sd=float(np.std(d/scale,ddof=1)*scale) if scale else 0.;z=stats.norm.ppf(.975);return dict(bias=mean,sample_sd=sd,agreement_low=mean-z*sd,agreement_high=mean+z*sd,pairs=n)
 if r=='stats.paired_tolerance_agreement':
  t=a['absolute_tolerance'];c=a['confidence_percent'];below=int(np.sum(d< -t));above=int(np.sum(d>t));within=n-below-above;ci=stats.binomtest(within,n).proportion_ci(c/100,method='wilson');return dict(within=within,below=below,above=above,pairs=n,agreement_fraction=within/n,wilson_low=ci.low,wilson_high=ci.high,absolute_tolerance=t,confidence_percent=c)
 dx=x-x[0];dy=y-y[0];cx=dx-dx.mean();cy=dy-dy.mean();bias=float(y[0]-x[0]+dy.mean()-dx.mean());scale=max(abs(bias),max(abs(cx)),max(abs(cy))) or 1;cx=cx/scale;cy=cy/scale
 if r=='stats.lin_concordance':
  vx=float(np.mean(cx*cx));vy=float(np.mean(cy*cy));cov=float(np.dot(cx,cy)/n);den=vx+vy+(bias/scale)**2;rho=float(stats.pearsonr(cx,cy).statistic) if vx>0 and vy>0 else None
  return dict(concordance=2*cov/den,pearson=rho,bias_correction=2*math.sqrt(vx)*math.sqrt(vy)/den if rho is not None else 0.,pairs=n)
 ratio=a['error_variance_ratio'];matrix=np.stack([cx,cy/math.sqrt(ratio)],axis=1);_,vectors=np.linalg.eigh(matrix.T@matrix);u=vectors[:,-1];slope=float(math.sqrt(ratio)*u[1]/u[0]);return dict(slope=slope,intercept=float(y.mean()-slope*x.mean()),error_variance_ratio=ratio,pairs=n)
def add(r,a):
 expected=oracle(r,a);actual=e.run(r,a,'execute');assert actual['status']=='EXECUTED',actual
 for k,v in expected.items():
  if v is None:assert actual['result'][k] is None
  else:assert math.isclose(actual['result'][k],v,rel_tol=2e-8,abs_tol=0 if 0<abs(v)<1e-50 else 1e-11),(r,a,k,actual['result'][k],v)
 valid.append(dict(route=r,args=a,expected={**expected,'assumption':actual['result']['assumption']},python_result=actual['result']))
for i in range(42):
 n=rng.randint(4,32);x=[rng.uniform(-10,10) for _ in range(n)];slope=rng.choice([-1,.5,1,2]);y=[slope*v+rng.uniform(-1,1)+rng.uniform(-.2,.2) for v in x];b=dict(reference=x,comparison=y)
 add('stats.bland_altman',b);add('stats.lin_concordance',b);add('stats.deming_fit',{**b,'error_variance_ratio':10**rng.uniform(-2,2)});add('stats.paired_tolerance_agreement',{**b,'absolute_tolerance':rng.uniform(0,3),'confidence_percent':[90,95,99][i%3]})
for x,y in (([1,2,3],[1,2,3]),([1,2,3],[1,2,4]),([1,2,3],[-1,-2,-3]),([1e-100,2e-100,3e-100],[2e-100,4e-100,6e-100]),([1e9,1e9+1,1e9+2],[1e9+2,1e9+3,1e9+4])):
 b=dict(reference=x,comparison=y);add('stats.bland_altman',b);add('stats.lin_concordance',b);add('stats.deming_fit',{**b,'error_variance_ratio':2});add('stats.paired_tolerance_agreement',{**b,'absolute_tolerance':0,'confidence_percent':95})
add('stats.lin_concordance',dict(reference=[1,1],comparison=[1,2]))
add('stats.paired_tolerance_agreement',dict(reference=[1,2,3],comparison=[0,3,4],absolute_tolerance=1,confidence_percent=95))
for r,a in [('stats.bland_altman',dict(reference=[1],comparison=[1])),('stats.bland_altman',dict(reference=[1,2],comparison=[1])),('stats.lin_concordance',dict(reference=[1,1],comparison=[1,1])),('stats.deming_fit',dict(reference=[1,1],comparison=[1,2],error_variance_ratio=1)),('stats.deming_fit',dict(reference=[1,2],comparison=[1,2],error_variance_ratio=0)),('stats.deming_fit',dict(reference=[1,2,3],comparison=[1,2,1],error_variance_ratio=1)),('stats.paired_tolerance_agreement',dict(reference=[1,2],comparison=[1,2],absolute_tolerance=-1,confidence_percent=95)),('stats.paired_tolerance_agreement',dict(reference=[1,2],comparison=[1,2],absolute_tolerance=1,confidence_percent=True)),('stats.paired_tolerance_agreement',dict(reference=[True,2],comparison=[1,2],absolute_tolerance=1,confidence_percent=95))]:
 assert e.run(r,a,'plan')['status']=='REFUSED';invalid.append(dict(route=r,args=a))
b=dict(reference=[10,20,30,40,50,60],comparison=[11,19,35,42,49,62]);steps=[dict(id='limits',route='stats.bland_altman',arguments=b),dict(id='concordance',route='stats.lin_concordance',arguments=b),dict(id='fit',route='stats.deming_fit',arguments={**b,'error_variance_ratio':1}),dict(id='tolerance',route='stats.paired_tolerance_agreement',arguments={**b,'absolute_tolerance':2,'confidence_percent':95})];wf=run_workflow(e,steps,'execute');assert wf['status']=='WORKFLOW_EXECUTED',wf
print('Independent oracle',len(valid),'positive',len(invalid),'negative; workflow',len(wf['steps']))
Path('p12p-references.json').write_text(json.dumps(dict(valid=valid,invalid=invalid,workflow=dict(steps=steps,python_result=wf)),indent=2)+'\n')
