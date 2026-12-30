import pathlib,sys,json,math,random,warnings
import numpy as np
from scipy.stats import f_oneway,mannwhitneyu
from scipy.special import gammaln
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
rng=random.Random(1214);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def example(groups):
 a=[np.asarray(g,dtype=float) for g in groups];n=sum(map(len,a));k=len(a);means=[float(x.mean()) for x in a];vars=[float(x.var(ddof=1)) for x in a]
 # Independent full variance decomposition and scipy F.
 allv=np.concatenate(a);within=sum((len(x)-1)*s for x,s in zip(a,vars));total=float(np.sum((allv-allv.mean())**2));between=total-within;dfw=n-k;dfb=k-1;msw=within/dfw
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');f=float(f_oneway(*a).statistic) if within>0 else None
 ss=[dict(n=len(x),mean=m,sample_variance=v) for x,m,v in zip(a,means,vars)]
 add('stats.one_way_anova_effects',dict(groups=groups),dict(groups=ss,items=n,df_between=dfb,df_within=dfw,ss_between=between,ss_within=within,f_statistic=f,eta_squared=between/total,omega_squared=(between-dfb*msw)/(total+msw),assumption='Independent groups; descriptive one-way ANOVA effect sizes, omega squared may be negative; no p-value, equal-variance or causal claim'))
 nt,nc=len(a[1]),len(a[0]);df=nt+nc-2;sd=math.sqrt(((nt-1)*vars[1]+(nc-1)*vars[0])/df);d=means[1]-means[0]
 if sd>0:
  j=float(np.exp(gammaln(df/2)-0.5*np.log(df/2)-gammaln((df-1)/2)));add('stats.hedges_g_summary',dict(treated=ss[1],control=ss[0]),dict(hedges_g=j*d/sd,cohen_d=d/sd,correction=j,df=df,assumption='Independent groups, pooled sample SD and exact small-sample gamma correction; sign treated minus control, no causal or significance claim'))
 if vars[0]>0:
  add('stats.glass_delta_summary',dict(treated=ss[1],control=ss[0]),dict(glass_delta=d/math.sqrt(vars[0]),control_sd=math.sqrt(vars[0]),assumption='Independent groups; standardizes treated minus control by control sample SD only; no causal or significance claim'))
 x,y=a[1],a[0];pairs=len(x)*len(y);z=np.subtract.outer(x,y);u=mannwhitneyu(x,y,alternative='two-sided').statistic;add('stats.cliffs_delta',dict(treated=groups[1],control=groups[0]),dict(delta=float(2*u/pairs-1),wins=int((z>0).sum()),losses=int((z<0).sum()),ties=int((z==0).sum()),pairs=pairs,assumption='Independent groups; empirical pairwise ordinal dominance, ties count zero, sign treated minus control'))
 return ss
groups=[[45,50,55,60,65,70],[61,62,63,64,65,66],[50,55,65,70,75,80]];ss=example(groups)
for n in list(range(2,42))+[128,256]:
 g=[[rng.randrange(-100,100)/10 for _ in range(n)], [rng.randrange(-70,110)/10 for _ in range(max(2,n-1))], [rng.randrange(-90,90)/10 for _ in range(max(2,n//2))]];example(g)
example([[0,1],[1,2],[2,3]]);example([[1,1],[2,2],[3,3]]);example([[0,1,2],[1,2,3],[1,2,3]]);example([[1e10+1,1e10+2,1e10+3],[1e10+2,1e10+3,1e10+4]])
for r,a in [('stats.one_way_anova_effects',dict(groups=[[1,1],[1,1]])),('stats.one_way_anova_effects',dict(groups=[[1],[1,2]])),('stats.hedges_g_summary',dict(treated={'n':2,'mean':1,'sample_variance':0},control={'n':2,'mean':0,'sample_variance':0})),('stats.hedges_g_summary',dict(treated={'n':True,'mean':1,'sample_variance':2},control=ss[0])),('stats.glass_delta_summary',dict(treated=ss[1],control={'n':2,'mean':0,'sample_variance':0})),('stats.glass_delta_summary',dict(treated=ss[1],control={'n':2,'mean':0,'sample_variance':-1})),('stats.cliffs_delta',dict(treated=[],control=[1])),('stats.cliffs_delta',dict(treated=[True],control=[1]))]:invalid.append(dict(route=r,args=a))
if '--generate' in sys.argv:
 descriptions={'stats.one_way_anova_effects':'Summarize independent groups and descriptive one-way ANOVA F, eta-squared and omega-squared.','stats.hedges_g_summary':'Exact small-sample bias-corrected standardized mean difference from independent group summaries.','stats.glass_delta_summary':'Directional standardized mean difference relative to the control group sample SD.','stats.cliffs_delta':'Empirical pairwise ordinal dominance with exact win/loss/tie counts.'};cases=[];examples={}
 for r,description in descriptions.items():
  q=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=q['args'],expected=q['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=q['args']
 for path,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=path.read_text().rstrip();assert old[-1]==end;path.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
from pocket_executor import Executor
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
steps=[dict(id='anova',route='stats.one_way_anova_effects',arguments=dict(groups=groups)),dict(id='hedges',route='stats.hedges_g_summary',arguments={'treated':{'$ref':'anova','path':'/groups/1'},'control':{'$ref':'anova','path':'/groups/0'}}),dict(id='glass',route='stats.glass_delta_summary',arguments={'treated':{'$ref':'anova','path':'/groups/1'},'control':{'$ref':'anova','path':'/groups/0'}}),dict(id='cliff',route='stats.cliffs_delta',arguments=dict(treated=groups[1],control=groups[0]))]
from workflow import run_workflow
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
(root/'p12n-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid,'workflow':{'steps':steps,'python_result':chain}},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS; actual four-step workflow PASS')
