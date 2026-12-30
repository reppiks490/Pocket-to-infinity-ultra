import pathlib,sys,json,math,random,itertools
import numpy as np
from scipy.stats import ks_2samp,kruskal,levene,rankdata
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1208);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def ks(x,y):
 n,m=len(x),len(y);result=ks_2samp(x,y,method='exact');total=math.comb(n+m,n)
 if n+m<=13:
  # Independent exhaustive labelings and ECDF evaluation (no lattice DP).
  pooled=sorted(x+y);obs=max(abs(sum(v<=cut for v in x)*m-sum(v<=cut for v in y)*n) for cut in pooled);extreme=0
  for p in itertools.combinations(range(n+m),n):
   q=set(p);extreme+=max(abs(sum(i in q for i in range(j))*m-(j-sum(i in q for i in range(j)))*n) for j in range(1,n+m+1))>=obs
  assert math.isclose(extreme/total,result.pvalue,abs_tol=1e-12)
 else:extreme=round(float(result.pvalue)*total)
 return dict(distance=float(result.statistic),p_value=float(result.pvalue),extreme=extreme,labelings=total,n=n,m=m)
def kw(g):
 pooled=np.array(sum(g,[]));_,counts=np.unique(pooled,return_counts=True);n=len(pooled);return dict(statistic=float(kruskal(*g).statistic),df=len(g)-1,group_sizes=list(map(len,g)),tie_correction=float(1-np.sum(counts**3-counts)/(n**3-n)))
def bf(g):return dict(statistic=float(levene(*g,center='median').statistic),df_between=len(g)-1,df_within=sum(map(len,g))-len(g),group_sizes=list(map(len,g)))
def pr(x,y,z):
 Z=np.column_stack([np.ones(len(z)),z]);u=np.array(x)-Z@np.linalg.lstsq(Z,x,rcond=None)[0];v=np.array(y)-Z@np.linalg.lstsq(Z,y,rcond=None)[0];return dict(partial_r=float(np.corrcoef(u,v)[0,1]),count=len(x),control_count=1)
for n in range(1,7):
 for m in range(1,7):
  v=rng.sample(range(80),n+m);x=v[:n];y=v[n:];add('stats.ks_two_sample_exact',{'x':x,'y':y},ks(x,y))
# Max-bound exact complete separation, independently known two extreme labelings.
add('stats.ks_two_sample_exact',{'x':list(range(25)),'y':list(range(25,50))},dict(distance=1,p_value=2/math.comb(50,25),extreme=2,labelings=math.comb(50,25),n=25,m=25))
for n in range(3,31):
 g=[[rng.randrange(-6,7) for _ in range(n+i)] for i in range(2+n%4)]
 add('stats.kruskal_wallis',{'groups':g},kw(g));add('stats.brown_forsythe_k_group',{'groups':g},bf(g))
 x=[rng.uniform(-3,6) for _ in range(n+1)];y=[rng.uniform(-3,6) for _ in x];z=[rng.uniform(-3,6) for _ in x];add('stats.partial_correlation',{'x':x,'y':y,'control':z},pr(x,y,z))
# Full matrix and vector bounds.
g=[[rng.randrange(-40,40) for _ in range(64)] for i in range(12)];add('stats.kruskal_wallis',{'groups':g},kw(g));add('stats.brown_forsythe_k_group',{'groups':g},bf(g));x=[rng.uniform(-10,10) for _ in range(256)];y=[rng.uniform(-10,10) for _ in x];z=[rng.uniform(-10,10) for _ in x];add('stats.partial_correlation',{'x':x,'y':y,'control':z},pr(x,y,z))
for r,a in [('stats.ks_two_sample_exact',{'x':[1,2],'y':[2,3]}),('stats.ks_two_sample_exact',{'x':list(range(26)),'y':[40]}),('stats.ks_two_sample_exact',{'x':[True],'y':[3]}),('stats.kruskal_wallis',{'groups':[[1,1],[1,1]]}),('stats.kruskal_wallis',{'groups':[[1],[1,2]]}),('stats.brown_forsythe_k_group',{'groups':[[1,1],[2,2]]}),('stats.brown_forsythe_k_group',{'groups':[[1,2],[2,3]]}),('stats.partial_correlation',{'x':[1,2,3,4],'y':[4,3,2,1],'control':[1,2,3,4]}),('stats.partial_correlation',{'x':[1,2,3,4],'y':[4,3,2,1],'control':[1,1,1,1]}),('stats.partial_correlation',{'x':[1,2,3,4],'y':[4,3,2],'control':[0,1,0,1]})]:invalid.append(dict(route=r,args=a))
if '--generate' in sys.argv:
 descriptions={'stats.ks_two_sample_exact':'Exact two-sided two-sample Kolmogorov-Smirnov test, independent continuous null and no pooled ties, n,m<=25.','stats.kruskal_wallis':'Kruskal-Wallis rank statistic with tie correction, independent groups; no asymptotic p-value.','stats.brown_forsythe_k_group':'Median-centered Brown-Forsythe variance comparison statistic, independent groups; no p-value.','stats.partial_correlation':'Pearson partial correlation controlling one supplied variable by residualization, descriptive association; no causal or significance claim.'};cases=[];examples={}
 for r,description in descriptions.items():
  c=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=c['args'],expected=c['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=c['args']
 for p,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=p.read_text().rstrip();assert old[-1]==end;p.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
 # Reload the module defining routes after insertion.
 import importlib,galaxy_compute;importlib.reload(galaxy_compute)
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p12h-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
