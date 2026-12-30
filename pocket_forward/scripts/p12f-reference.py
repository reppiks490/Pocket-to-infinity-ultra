import pathlib,sys,json,math,random,itertools
from fractions import Fraction as F
import numpy as np
from scipy.stats import beta,hypergeom
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1206);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=2e-11),(x,y)
 else:assert x==y,(x,y)
for n in (1,2,3,5,10,20,50,100,256):
 for k in sorted({0,n,n//2,max(0,n-1),min(1,n)}):
  for a in (.000001,.05,.5):
   lo=0 if k==0 else beta.ppf(a/2,k,n-k+1);hi=1 if k==n else beta.ppf(1-a/2,k+1,n-k)
   add('stats.clopper_pearson',{'trials':n,'successes':k,'alpha':a},{'estimate':k/n,'lower':float(lo),'upper':float(hi),'confidence':1-a,'trials':n,'successes':k})
for n in range(3,20):
 for trial in range(3):
  t=np.array([rng.randrange(0,6) for _ in range(n)]);ev=np.array([rng.randrange(2) for _ in t]);g=np.array([0,1]+[rng.randrange(2) for _ in range(n-2)])
  obs=float(np.sum(ev*g));expect=var=0.
  for tm in np.unique(t[ev==1]):
   risk=t>=tm;N=int(risk.sum());K=int(g[risk].sum());d=int(np.sum((t==tm)&(ev==1)))
   dist=hypergeom(N,K,d);expect+=float(dist.mean());var+=float(dist.var()) if N>1 else 0
  if var>0:add('stats.logrank_two_sample',{'times':t.tolist(),'events':ev.tolist(),'groups':g.tolist()},{'observed_group1':obs,'expected_group1':expect,'variance':var,'statistic':(obs-expect)**2/var,'df':1,'count':n})
  y=np.array([rng.randrange(2) for _ in range(n)]);p=np.array([rng.choice([0,.25,.5,.75,1]) for _ in y]);keys=np.unique(p);matrix=(p[:,None]==keys);freq=matrix.sum(axis=0);rates=(matrix.T@y)/freq;base=float(y.mean());rel=float(np.dot(freq,(keys-rates)**2)/n);res=float(np.dot(freq,(rates-base)**2)/n);brier=float(np.mean((y-p)**2));unc=base*(1-base);assert abs(brier-(rel-res+unc))<1e-12
  add('forecast.brier_decomposition',{'actual':y.tolist(),'probabilities':p.tolist()},{'brier':brier,'reliability':rel,'resolution':res,'uncertainty':unc,'base_rate':base,'groups':[{'probability':float(k),'count':int(c),'observed_rate':float(r)} for k,c,r in zip(keys,freq,rates)],'count':n})
  k=2+n%5;actual=[rng.randrange(-2,3) for _ in range(n)];ens=[[rng.randrange(-2,3) for _ in range(k)] for _ in actual];counts=[F(0)]*(k+1);ties=0
  # Independent ordering of the distinguished observation among random tied members.
  for y,row in zip(actual,ens):
   possible=[]
   for perm in itertools.permutations(range(k+1)):
    z=(row+[y]);rank=sorted(perm,key=lambda j:z[j]).index(k);possible.append(rank)
   for j in range(k+1):counts[j]+=F(possible.count(j),len(possible))
   ties+=len(set(possible))>1
  expected=F(n,k+1);q=sum((c-expected)**2/expected for c in counts)
  add('forecast.ensemble_rank_histogram',{'actual':actual,'ensemble':ens},{'rank_counts':[float(c) for c in counts],'expected_per_rank':float(expected),'count':n,'ensemble_size':k,'tied_cases':ties,'chi_square_descriptive':float(q)})
# bounded maximum plus extreme probability controls
add('forecast.ensemble_rank_histogram',{'actual':[0]*256,'ensemble':[[0]*32]*256},{'rank_counts':[256/33]*33,'expected_per_rank':256/33,'count':256,'ensemble_size':32,'tied_cases':256,'chi_square_descriptive':0})
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-4:]
for c in cases:add(c['route'],c['args'],c['expected']);invalid.append(dict(route=c['route'],args=c['invalid']))
for route,args in [('stats.clopper_pearson',{'trials':257,'successes':1,'alpha':.05}),('stats.clopper_pearson',{'trials':1,'successes':0,'alpha':1e-8}),('stats.clopper_pearson',{'trials':True,'successes':0,'alpha':.05}),('stats.logrank_two_sample',{'times':[1,2],'events':[1,1],'groups':[1,1]}),('forecast.brier_decomposition',{'actual':[1,0],'probabilities':[.2]}),('forecast.ensemble_rank_histogram',{'actual':[1],'ensemble':[[0]*33]})]:invalid.append(dict(route=route,args=args))
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p12f-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
