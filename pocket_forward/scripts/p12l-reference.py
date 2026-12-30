import pathlib,sys,json,math,random
from fractions import Fraction
import numpy as np
from sklearn.metrics import roc_auc_score
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
rng=random.Random(1212);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def calibration(c,z,b):
 edges=[i/b for i in range(b+1)];n=np.histogram(c,bins=edges)[0];tot=np.histogram(c,bins=edges,weights=c)[0];obs=np.histogram(c,bins=edges,weights=z)[0];r=[dict(bin=i,count=int(v),mean_confidence=float(tot[i]/v) if v else None,observed_frequency=float(obs[i]/v) if v else None) for i,v in enumerate(n)];return r,float(np.sum(np.abs(tot-obs))/len(c))
def example(y,p,k,b):
 n=len(y);a=np.asarray(p);c=np.max(a,axis=1).tolist();z=(np.argmax(a,axis=1)==np.asarray(y)).astype(int).tolist();rr,e=calibration(c,z,b)
 add('stats.top_label_calibration',dict(truth=y,probabilities=p,categories=k,bins=b),dict(bins=rr,ece=e,confidence=c,correct=z,items=n,assumption='Equal-width bins [lo,hi), last includes 1; ties choose lowest class code; ECE is sample- and bin-dependent'))
 classes=[]
 for j in range(k):
  v=(np.asarray(y)==j).astype(int);x,ee=calibration(a[:,j],v,b);classes.append(dict(category=j,support=int(v.sum()),bins=x,ece=ee))
 add('stats.classwise_calibration',dict(truth=y,probabilities=p,categories=k,bins=b),dict(classes=classes,macro_ece=sum(x['ece'] for x in classes)/k,items=n,assumption='One-vs-rest probability calibration, equal-width bins; absent classes included with observed frequency zero'))
 # Independent threshold-mask enumeration, exact rational coverage, risk and area.
 points=[];area=Fraction(0);prev=0
 for th in sorted(set(c),reverse=True):
  included=[t for x,t in zip(c,z) if x>=th];count=len(included);risk=Fraction(count-sum(included),count);area+=Fraction(count-prev,n)*risk;prev=count;points.append(dict(threshold=th,coverage=count/n,risk=float(risk),retained=count))
 add('stats.selective_risk_curve',dict(confidence=c,correct=z),dict(points=points,grouped_aurc=float(area),items=n,assumption='Equal-confidence items retained together; right-endpoint grouped area is descriptive, not a recommended threshold'))
 classes=[];scores=[]
 for j in range(k):
  v=np.asarray(y)==j;s=int(v.sum());auc=float(roc_auc_score(v,a[:,j])) if 0<s<n else None;classes.append(dict(category=j,support=s,auc=auc))
  if auc is not None:scores.append(auc)
 add('stats.multiclass_ovr_auc',dict(truth=y,probabilities=p,categories=k),dict(classes=classes,macro_auc=sum(scores)/len(scores) if scores else None,defined_classes=len(scores),items=n,assumption='One-vs-rest discrimination AUC, equal class weight; undefined absent or all-positive classes excluded; not calibration'))
y=[0,0,0,1,1,1,2,2,2,0,1,2];p=[[.9,.05,.05],[.8,.1,.1],[.7,.2,.1],[.9,.05,.05],[.1,.8,.1],[.2,.7,.1],[.1,.1,.8],[.1,.8,.1],[.1,.1,.8],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6]];example(y,p,3,5)
for n in list(range(2,41))+[256]:
 k=2+n%11;yy=[rng.randrange(k) for _ in range(n)];v=[[rng.random()+.01 for _ in range(k)] for _ in yy];q=[[x/sum(row) for x in row] for row in v];example(yy,q,k,2+n%19)
example([0,1,2,0,1,2],[[1.,0,0],[.5,.5,0],[0,0,1],[.6,.3,.1],[.4,.4,.2],[.2,.2,.6]],3,10)
example([0,0],[[1,0,0],[1,0,0]],3,4)
for r,a in [('stats.top_label_calibration',dict(truth=[0],probabilities=[[.3,.3]],categories=2,bins=5)),('stats.top_label_calibration',dict(truth=[0],probabilities=[[.5,.5]],categories=2,bins=21)),('stats.classwise_calibration',dict(truth=[2],probabilities=[[.5,.5]],categories=2,bins=5)),('stats.classwise_calibration',dict(truth=[True],probabilities=[[.5,.5]],categories=2,bins=5)),('stats.selective_risk_curve',dict(confidence=[.5,.7],correct=[1])),('stats.selective_risk_curve',dict(confidence=[1.1],correct=[0])),('stats.multiclass_ovr_auc',dict(truth=[0,1],probabilities=[[1,0]],categories=2)),('stats.multiclass_ovr_auc',dict(truth=[0],probabilities=[[1.1,-.1]],categories=2))]:invalid.append(dict(route=r,args=a))
if '--generate' in sys.argv:
 descriptions={'stats.top_label_calibration':'Estimate confidence calibration of top predicted labels, output equal-width reliability bins and ECE.','stats.classwise_calibration':'Compute per-class one-vs-rest calibration, reliability bins and macro ECE.','stats.selective_risk_curve':'Describe risk versus coverage with grouped confidence ties and grouped area, not an operating recommendation.','stats.multiclass_ovr_auc':'Calculate one-vs-rest AUC by class and macro across defined classes; discrimination not calibration.'};cases=[];examples={}
 for r,description in descriptions.items():
  q=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=q['args'],expected=q['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=q['args']
 for path,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=path.read_text().rstrip();assert old[-1]==end;path.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
from pocket_executor import Executor
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
steps=[dict(id='top',route='stats.top_label_calibration',arguments=dict(truth=y,probabilities=p,categories=3,bins=5)),dict(id='risk',route='stats.selective_risk_curve',arguments={'confidence':{'$ref':'top','path':'/confidence'},'correct':{'$ref':'top','path':'/correct'}}),dict(id='classwise',route='stats.classwise_calibration',arguments=dict(truth=y,probabilities=p,categories=3,bins=5)),dict(id='auc',route='stats.multiclass_ovr_auc',arguments=dict(truth=y,probabilities=p,categories=3))]
from workflow import run_workflow
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
(root/'p12l-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid,'workflow':{'steps':steps,'python_result':chain}},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS; actual four-step workflow PASS')
