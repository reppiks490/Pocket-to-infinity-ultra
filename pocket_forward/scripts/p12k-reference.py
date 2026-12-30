import pathlib,sys,json,math,random,warnings
import numpy as np
from sklearn.metrics import confusion_matrix,accuracy_score,balanced_accuracy_score,f1_score,matthews_corrcoef,precision_recall_fscore_support,log_loss
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
rng=random.Random(1211);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def example(y,p,probs,k):
 labs=list(range(k));n=len(y);m=confusion_matrix(y,p,labels=labs).tolist()
 add('stats.multiclass_confusion',dict(truth=y,predicted=p,categories=k),dict(confusion=m,items=n,categories=k,assumption='Rows are supplied truth, columns predictions; no claim labels are valid or representative'))
 pr,re,f,s=precision_recall_fscore_support(y,p,labels=labs,zero_division=np.nan)
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');bal=balanced_accuracy_score(y,p);mcc=matthews_corrcoef(y,p) if len(set(y))>1 and len(set(p))>1 else None
 conv=lambda v:[None if np.isnan(x) else float(x) for x in v]
 add('stats.multiclass_metrics',dict(confusion=m),dict(accuracy=accuracy_score(y,p),balanced_accuracy=bal,macro_f1=f1_score(y,p,average='macro',zero_division=0),mcc=mcc,precision=conv(pr),recall=conv(re),f1=conv(f),support=s.tolist(),items=n,assumption='Balanced accuracy averages observed truth classes; macro F1 averages classes present in truth or predictions; undefined class metrics and MCC are null'))
 # Independent sklearn log-loss and numpy one-hot squared norm.
 add('stats.multiclass_log_loss',dict(truth=y,probabilities=probs,categories=k),dict(log_loss=log_loss(y,probs,labels=labs),items=n,categories=k,assumption='Natural logarithm; exact zero assigned to observed class is refused rather than clipped'))
 add('stats.multiclass_brier',dict(truth=y,probabilities=probs,categories=k),dict(brier=float(np.linalg.norm(np.asarray(probs)-np.eye(k)[y],axis=1).__pow__(2).mean()),items=n,categories=k,assumption='Unscaled multiclass squared probability error, range 0 to 2; lower is better on supplied labels only'))
y=[0,0,0,0,0,0,1,1,2,2,2,2];p=[0,0,0,0,0,0,0,0,2,2,1,2];probs=[[.7,.2,.1] if j==0 else [.1,.7,.2] if j==1 else [.1,.2,.7] for j in p];example(y,p,probs,3)
for n in list(range(2,41))+[256]:
 k=2+n%11;yy=[rng.randrange(k) for _ in range(n)];pp=[rng.randrange(k) for _ in range(n)];v=[[rng.random()+.01 for _ in range(k)] for _ in yy];qq=[[x/sum(row) for x in row] for row in v];example(yy,pp,qq,k)
example([0,0],[0,0],[[1.,0.,0.],[1.,0.,0.]],3)
for r,a in [('stats.multiclass_confusion',dict(truth=[0,1],predicted=[0],categories=2)),('stats.multiclass_confusion',dict(truth=[True],predicted=[0],categories=2)),('stats.multiclass_metrics',dict(confusion=[[0,0],[0,0]])),('stats.multiclass_metrics',dict(confusion=[[1,2,3],[1,2,3]])),('stats.multiclass_log_loss',dict(truth=[0],probabilities=[[0,1]],categories=2)),('stats.multiclass_log_loss',dict(truth=[0],probabilities=[[.4,.4]],categories=2)),('stats.multiclass_brier',dict(truth=[0],probabilities=[[.4,.7]],categories=2)),('stats.multiclass_brier',dict(truth=[0],probabilities=[[1.1,-.1]],categories=2))]:invalid.append(dict(route=r,args=a))
if '--generate' in sys.argv:
 descriptions={'stats.multiclass_confusion':'Build labelled multiclass confusion matrix, rows truth and columns predictions.','stats.multiclass_metrics':'Evaluate confusion matrix with class precision, recall, F1, balanced accuracy and MCC; absent cases are null.','stats.multiclass_log_loss':'Mean natural-log probability loss for supplied labels; zero observed probability refused.','stats.multiclass_brier':'Unscaled multiclass Brier score (0 to 2) from complete probability vectors and supplied labels.'};cases=[];examples={}
 for r,description in descriptions.items():
  q=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=q['args'],expected=q['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=q['args']
 for path,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=path.read_text().rstrip();assert old[-1]==end;path.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
from pocket_executor import Executor
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
steps=[dict(id='confusion',route='stats.multiclass_confusion',arguments=dict(truth=y,predicted=p,categories=3)),dict(id='metrics',route='stats.multiclass_metrics',arguments={'confusion':{'$ref':'confusion','path':'/confusion'}}),dict(id='logloss',route='stats.multiclass_log_loss',arguments=dict(truth=y,probabilities=probs,categories=3)),dict(id='brier',route='stats.multiclass_brier',arguments=dict(truth=y,probabilities=probs,categories=3))]
from workflow import run_workflow
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
(root/'p12k-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid,'workflow':{'steps':steps,'python_result':chain}},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS; actual four-step workflow PASS')
