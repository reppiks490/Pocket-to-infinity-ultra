import pathlib,sys,json,math,random,itertools
from fractions import Fraction
from collections import Counter
import numpy as np
from sklearn.metrics import cohen_kappa_score,confusion_matrix
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1210);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def pair(x,y,k):
 n=len(x);m=confusion_matrix(x,y,labels=list(range(k))).tolist();obs=Fraction(sum(a==b for a,b in zip(x,y)),n);exp=sum(Fraction(v*Counter(y)[c],n*n) for c,v in Counter(x).items());kappa=(obs-exp)/(1-exp);assert math.isclose(kappa,cohen_kappa_score(x,y,labels=list(range(k))),abs_tol=1e-12)
 add('stats.cohen_kappa',dict(ratings_a=x,ratings_b=y,categories=k),dict(kappa=float(kappa),observed_agreement=float(obs),expected_agreement=float(exp),confusion=m,items=n,categories=k,assumption='Two raters, paired complete nominal labels; agreement is not ground-truth accuracy'))
 for mode,power in [('linear',1),('quadratic',2)]:
  w=lambda a,b:Fraction(abs(a-b)**power,(k-1)**power);o=sum(w(a,b) for a,b in zip(x,y))/n;e=sum(w(a,b) for a in x for b in y)/(n*n);q=1-o/e;assert math.isclose(q,cohen_kappa_score(x,y,labels=list(range(k)),weights=mode),abs_tol=1e-12)
  add('stats.weighted_kappa',dict(confusion=m,weighting=mode),dict(kappa=float(q),observed_disagreement=float(o),expected_disagreement=float(e),weighting=mode,items=n,categories=k,assumption='Ordered equally spaced category codes; weighting measures disagreement, not correctness'))
 return m
def fleiss(labels,k):
 n=len(labels);r=len(labels[0]);all_labels=sum(labels,[]);c=Counter(all_labels);o=Fraction(sum(x==y for row in labels for x,y in itertools.combinations(row,2)),n*math.comb(r,2));e=sum(Fraction(v*v,(n*r)**2) for v in c.values());m=[[row.count(j) for j in range(k)] for row in labels]
 add('stats.fleiss_kappa',dict(counts=m),dict(kappa=float((o-e)/(1-e)),observed_agreement=float(o),expected_agreement=float(e),items=n,raters_per_item=r,categories=k,assumption='Equal complete rating counts per item, nominal labels; no rater identity or ground truth'));return m
def icc(m):
 # Independent orthogonal two-way ANOVA projection matrices (not scalar residual loop).
 a=np.asarray(m,dtype=float);n,k=a.shape;on=np.ones((n,n))/n;ok=np.ones((k,k))/k;pn=np.eye(n)-on;pk=np.eye(k)-ok;ss=lambda x:float(np.sum(x*x));mr=ss(pn@a@ok)/(n-1);mc=ss(on@a@pk)/(k-1);me=ss(pn@a@pk)/((n-1)*(k-1));q=(mr-me)/(mr+(k-1)*me+k*(mc-me)/n)
 add('stats.icc_absolute_single',dict(ratings=m),dict(icc=q,items=n,raters=k,model='ICC(2,1) two-way random absolute agreement single measure',assumption='Same complete set of raters for all items; descriptive ICC, no confidence interval or validity claim'))
a=[0,0,1,1,2,2,2,1,0,2,1,0];b=[0,1,1,1,2,1,2,2,0,2,0,0];c=[0,0,1,2,2,1,2,1,1,2,1,0];m=pair(a,b,3);counts=fleiss([list(v) for v in zip(a,b,c)],3);numeric=[[84,80,82],[71,69,70],[92,95,90],[60,65,62],[75,73,76],[89,90,91]];icc(numeric)
for n in range(3,31):
 k=2+n%7;x=[rng.randrange(k) for _ in range(n)];y=[rng.randrange(k) for _ in range(n)];x[0]=0;y[0]=1;x[-1]=1;y[-1]=0;pair(x,y,k)
 r=2+n%6;ls=[[rng.randrange(k) for _ in range(r)] for _ in range(n)];ls[0][0]=0;ls[-1][-1]=1;fleiss(ls,k)
 ratings=[[rng.uniform(0,10)+i*.25+j*.6 for j in range(r)] for i in range(n)];icc(ratings)
# full caps + exact complete disagreement and perfect alignment
pair([0,1]*128,[1,0]*128,2);pair([i%12 for i in range(256)],[i%12 for i in range(256)],12);fleiss([[i%12]*64 for i in range(256)],12);icc([[i*2+j*.3 for j in range(24)] for i in range(128)])
for r,a0 in [('stats.cohen_kappa',{'ratings_a':[1,1],'ratings_b':[1,1],'categories':2}),('stats.cohen_kappa',{'ratings_a':[0,2],'ratings_b':[0,1],'categories':2}),('stats.cohen_kappa',{'ratings_a':[True,0],'ratings_b':[0,1],'categories':2}),('stats.weighted_kappa',{'confusion':[[2,0],[0,0]],'weighting':'linear'}),('stats.weighted_kappa',{'confusion':[[1,2,3],[1,2,3]],'weighting':'linear'}),('stats.weighted_kappa',{'confusion':[[1,2],[3,4]],'weighting':'cubic'}),('stats.fleiss_kappa',{'counts':[[2,0],[2,0]]}),('stats.fleiss_kappa',{'counts':[[1,1],[1,2]]}),('stats.icc_absolute_single',{'ratings':[[1,1],[1,1]]}),('stats.icc_absolute_single',{'ratings':[[1,2],[3]]})]:invalid.append(dict(route=r,args=a0))
if '--generate' in sys.argv:
 descriptions={'stats.cohen_kappa':'Nominal paired reviewer agreement beyond chance, with confusion matrix; not accuracy.','stats.weighted_kappa':'Linear or quadratic ordinal weighted kappa from confusion matrix; assumes equally spaced category codes.','stats.fleiss_kappa':'Nominal multi-rater agreement beyond chance from equal complete category counts per item.','stats.icc_absolute_single':'Two-way random absolute agreement single-measure ICC(2,1) for complete numeric ratings; descriptive, no confidence interval.'};cases=[];examples={}
 for r,description in descriptions.items():
  q=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=q['args'],expected=q['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=q['args']
 for p,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=p.read_text().rstrip();assert old[-1]==end;p.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
 import importlib,galaxy_compute;importlib.reload(galaxy_compute)
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
# Complete synthetic review audit: pair nominal → use exact confusion in ordinal adjustment → multi-rater → numeric agreement.
steps=[dict(id='nominal',route='stats.cohen_kappa',arguments=dict(ratings_a=a,ratings_b=b,categories=3)),dict(id='ordinal',route='stats.weighted_kappa',arguments={'confusion':{'$ref':'nominal','path':'/confusion'},'weighting':'quadratic'}),dict(id='three_reviewers',route='stats.fleiss_kappa',arguments=dict(counts=counts)),dict(id='numeric',route='stats.icc_absolute_single',arguments=dict(ratings=numeric))]
from workflow import run_workflow
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
(root/'p12j-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid,'workflow':{'steps':steps,'python_result':chain}},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS; actual four-step workflow PASS')
