import pathlib,sys,json,math,random
from fractions import Fraction
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
rng=random.Random(1213);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def qrank(s,alpha):
 n=len(s);rank=math.ceil(Fraction((n+1)*(10000-alpha),10000));return (float(np.partition(s,rank-1)[rank-1]) if rank<=n else 1,rank,rank>n)
def example(y,p,k,alpha,yy,pp):
 n=len(y);a=np.asarray(p);labels=np.asarray(y);scores=1-a[np.arange(n),labels];t,rank,trivial=qrank(scores,alpha)
 add('stats.conformal_class_calibrate',dict(truth=y,probabilities=p,categories=k,alpha_basis_points=alpha),dict(thresholds=[t]*k,rank=rank,items=n,trivial_full_set=trivial,alpha_basis_points=alpha,assumption='Marginal split conformal LAC: exchangeable held-out calibration and new examples, fixed previously trained predictor; no actual coverage guarantee without assumptions'))
 classes=[]
 for j in range(k):
  x=scores[labels==j];t,rank,trivial=qrank(x,alpha);classes.append(dict(category=j,n=len(x),threshold=t,rank=rank,trivial_include_class=trivial))
 thresholds=[x['threshold'] for x in classes]
 add('stats.conformal_classwise_calibrate',dict(truth=y,probabilities=p,categories=k,alpha_basis_points=alpha),dict(thresholds=thresholds,by_class=classes,items=n,alpha_basis_points=alpha,assumption='Class-conditional split conformal LAC under within-class exchangeability and fixed predictor; rare or absent class can be included trivially'))
 # Independent vectorized boolean matrix determines sets and empirical coverage.
 m=1-np.asarray(pp)<=np.asarray(thresholds);nn=len(yy);sets=[np.flatnonzero(row).tolist() for row in m];sizes=m.sum(axis=1);mean=float(sizes.mean());empty=int((sizes==0).sum())
 add('stats.conformal_class_sets',dict(probabilities=pp,thresholds=thresholds,categories=k),dict(sets=sets,items=nn,categories=k,mean_size=mean,empty_sets=empty,assumption='Set uses inclusive score 1-probability <= corresponding supplied threshold; no coverage claim without independent calibration'))
 yy=np.asarray(yy);hit=m[np.arange(nn),yy];classes=[]
 for j in range(k):
  q=hit[yy==j];classes.append(dict(category=j,items=len(q),covered=int(q.sum()),coverage=float(q.mean()) if len(q) else None))
 add('stats.conformal_class_evaluate',dict(truth=yy.tolist(),sets=sets,categories=k),dict(items=nn,covered=int(hit.sum()),coverage=float(hit.mean()),mean_size=mean,empty_sets=empty,by_class=classes,assumption='Empirical coverage on supplied labels; use untouched test set and independently verified label quality; no future performance conclusion'))
 return thresholds
y=[0,1,2]*6;p=[]
for i,j in enumerate(y):
 v=[.1+.025*(i//3)]*3;v[j]=1-2*v[j];p.append(v)
yy=[0,1,2,0,1,2];pp=[[.9,.05,.05],[.1,.8,.1],[.2,.3,.5],[.4,.4,.2],[.2,.4,.4],[.1,.1,.8]]
t=example(y,p,3,2000,yy,pp)
for n in list(range(1,41))+[256]:
 k=2+n%11;y0=[rng.randrange(k) for _ in range(n)];v=[[rng.random()+.01 for _ in range(k)] for _ in y0];p0=[[x/sum(row) for x in row] for row in v];yy0=[rng.randrange(k) for _ in range(n)];v=[[rng.random()+.01 for _ in range(k)] for _ in yy0];pp0=[[x/sum(row) for x in row] for row in v];example(y0,p0,k,[1,1000,2000,2500,5000,9999][n%6],yy0,pp0)
example([0,0],[[1,0,0],[1,0,0]],3,1000,[0,1,2],[[1,0,0],[0,1,0],[0,0,1]])
example([0,1],[[1,0],[0,1]],2,9999,[0,1],[[.5,.5],[0,1]])
for r,a in [('stats.conformal_class_calibrate',dict(truth=[0],probabilities=[[.5,.5]],categories=2,alpha_basis_points=0)),('stats.conformal_class_calibrate',dict(truth=[0,1],probabilities=[[.5,.5]],categories=2,alpha_basis_points=1000)),('stats.conformal_classwise_calibrate',dict(truth=[True],probabilities=[[.5,.5]],categories=2,alpha_basis_points=1000)),('stats.conformal_classwise_calibrate',dict(truth=[0],probabilities=[[.2,.2]],categories=2,alpha_basis_points=1000)),('stats.conformal_class_sets',dict(probabilities=[[.5,.5]],thresholds=[0],categories=2)),('stats.conformal_class_sets',dict(probabilities=[[.5,.5]],thresholds=[1.1,0],categories=2)),('stats.conformal_class_evaluate',dict(truth=[0],sets=[[0,0]],categories=2)),('stats.conformal_class_evaluate',dict(truth=[0],sets=[[2]],categories=2))]:invalid.append(dict(route=r,args=a))
if '--generate' in sys.argv:
 descriptions={'stats.conformal_class_calibrate':'Marginal split conformal classification LAC threshold with exact finite-sample rank; rare sample may yield full set.','stats.conformal_classwise_calibrate':'Class-conditional split conformal LAC thresholds with explicit rare or absent class handling.','stats.conformal_class_sets':'Generate bounded classification prediction sets using supplied class thresholds.','stats.conformal_class_evaluate':'Measure empirical prediction-set coverage, size, and class coverage on supplied independent labels.'};cases=[];examples={}
 for r,description in descriptions.items():
  q=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=q['args'],expected=q['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=q['args']
 for path,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=path.read_text().rstrip();assert old[-1]==end;path.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
from pocket_executor import Executor
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
steps=[dict(id='marginal',route='stats.conformal_class_calibrate',arguments=dict(truth=y,probabilities=p,categories=3,alpha_basis_points=2000)),dict(id='classwise',route='stats.conformal_classwise_calibrate',arguments=dict(truth=y,probabilities=p,categories=3,alpha_basis_points=2000)),dict(id='sets',route='stats.conformal_class_sets',arguments={'probabilities':pp,'thresholds':{'$ref':'classwise','path':'/thresholds'},'categories':3}),dict(id='evaluate',route='stats.conformal_class_evaluate',arguments={'truth':yy,'sets':{'$ref':'sets','path':'/sets'},'categories':3})]
from workflow import run_workflow
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
(root/'p12m-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid,'workflow':{'steps':steps,'python_result':chain}},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS; actual four-step workflow PASS')
