import pathlib,sys,json,math,random
from scipy.stats import norm
from scipy.stats.contingency import relative_risk,odds_ratio
from scipy.optimize import brentq
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1209);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
def reference(a):
 sa,na,sb,nb,c=[a[k] for k in ('success_a','total_a','success_b','total_b','confidence_percent')];pa,pb=sa/na,sb/nb;z=norm.ppf(.5+c/200);base=dict(rate_a=pa,rate_b=pb,confidence_percent=c,orientation='B compared with A')
 # Independent numerical inversion of the score inequality instead of closed form Wilson implementation.
 def score(p,n):
  f=lambda q:abs(p-q)-z*math.sqrt(q*(1-q)/n)
  lo=0 if p==0 else brentq(f,0,p if p<1 else 1-1e-12,xtol=1e-15)
  hi=1 if p==1 else brentq(f,p if p>0 else 1e-12,1,xtol=1e-15)
  return lo,hi
 la,ua=score(pa,na);lb,ub=score(pb,nb);d=pb-pa
 add('stats.newcombe_difference_ci',a,{**base,'difference':d,'ci_low':max(-1,d-math.sqrt((pb-lb)**2+(ua-pa)**2)),'ci_high':min(1,d+math.sqrt((ub-pb)**2+(pa-la)**2)),'assumption':'Independent binomial groups, Newcombe Wilson-score approximate interval'})
 if min(sa,sb,na-sa,nb-sb)>=5:
  r=relative_risk(sb,nb,sa,na);ci=r.confidence_interval(c/100);add('stats.relative_risk_log_ci',a,{**base,'relative_risk':float(r.relative_risk),'ci_low':float(ci.low),'ci_high':float(ci.high),'assumption':'Independent binomial groups, Katz log risk-ratio approximate interval'})
  r=odds_ratio([[sb,nb-sb],[sa,na-sa]],kind='sample');ci=r.confidence_interval(c/100);add('stats.odds_ratio_log_ci',a,{**base,'odds_ratio':float(r.statistic),'ci_low':float(ci.low),'ci_high':float(ci.high),'assumption':'Independent binomial groups, log odds-ratio Wald approximate interval'})
def sample(a):
 p,m,c=[a[k] for k in ('expected_proportion','margin','confidence_percent')];z=norm.ppf(.5+c/200);error=lambda n:z*math.sqrt(p*(1-p)/n);n=int(math.ceil(z*z*p*(1-p)/m**2));assert error(n)<=m+1e-15 and (n==1 or error(n-1)>m-1e-15)
 add('stats.proportion_sample_size',a,dict(minimum_sample_size=n,expected_proportion=p,target_margin=m,estimated_margin=error(n),confidence_percent=c,assumption='Independent simple random sampling, normal approximation; no design effect or nonresponse adjustment'))
trial=dict(success_a=34,total_a=200,success_b=54,total_b=200,confidence_percent=95)
reference(trial);sample(dict(expected_proportion=.27,margin=.05,confidence_percent=95))
for c in (90,95,99):
 for sa,na,sb,nb in [(0,1,0,1),(1,1,1,1),(0,50,50,50),(100,100,0,50),(5,10,5,10),(100000,1000000,125000,999999)]+[(rng.randint(5,90),100+rng.randint(0,100),rng.randint(5,90),100+rng.randint(0,100)) for _ in range(18)]:reference(dict(success_a=sa,total_a=na,success_b=sb,total_b=nb,confidence_percent=c))
 for p in (.01,.1,.27,.5,.99):
  for m in (.001,.03,.1,.5):sample(dict(expected_proportion=p,margin=m,confidence_percent=c))
for r,a in [('stats.newcombe_difference_ci',{**trial,'success_a':201}),('stats.newcombe_difference_ci',{**trial,'total_a':0}),('stats.newcombe_difference_ci',{**trial,'confidence_percent':91}),('stats.newcombe_difference_ci',{**trial,'success_a':True}),('stats.relative_risk_log_ci',{**trial,'success_a':0}),('stats.relative_risk_log_ci',{**trial,'success_b':4}),('stats.odds_ratio_log_ci',{**trial,'success_a':199}),('stats.odds_ratio_log_ci',{**trial,'success_b':0}),('stats.proportion_sample_size',{'expected_proportion':0,'margin':.05,'confidence_percent':95}),('stats.proportion_sample_size',{'expected_proportion':.5,'margin':.00001,'confidence_percent':95}),('stats.proportion_sample_size',{'expected_proportion':True,'margin':.05,'confidence_percent':95})]:invalid.append(dict(route=r,args=a))
if '--generate' in sys.argv:
 descriptions={'stats.newcombe_difference_ci':'Compare independent group rates B minus A with Newcombe Wilson score confidence interval (approximate).','stats.relative_risk_log_ci':'Relative success probability B/A with Katz log approximate confidence interval; each cell >=5.','stats.odds_ratio_log_ci':'Success odds ratio B/A with log Wald approximate confidence interval; each cell >=5.','stats.proportion_sample_size':'Plan sample size for estimated proportion margin under independent simple random sampling and normal approximation.'};cases=[];examples={}
 for r,description in descriptions.items():
  c=next(x for x in rows if x['route']==r);cases.append(dict(route=r,description=description,args=c['args'],expected=c['expected'],invalid=next(x['args'] for x in invalid if x['route']==r)));examples[r]=c['args']
 for p,new,end in [(root/'execution-bridge/galaxy-cases.json',cases,']'),(root/'galaxy/examples.json',examples,'}')]:
  old=p.read_text().rstrip();assert old[-1]==end;p.write_text(old[:-1].rstrip()+',\n'+'\n'.join(json.dumps(new,indent=2).splitlines()[1:-1])+'\n'+end+'\n')
 import importlib,galaxy_compute;importlib.reload(galaxy_compute)
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
# Complete synthetic A/B survey chain: effect size and uncertainty, then plan a follow-up sample from observed B rate.
steps=[dict(id='difference',route='stats.newcombe_difference_ci',arguments=trial),dict(id='relative',route='stats.relative_risk_log_ci',arguments=trial),dict(id='odds',route='stats.odds_ratio_log_ci',arguments=trial),dict(id='followup',route='stats.proportion_sample_size',arguments={'expected_proportion':{'$ref':'difference','path':'/rate_b'},'margin':.05,'confidence_percent':95})]
from workflow import run_workflow
chain=run_workflow(e,steps,'execute');assert chain['status']=='WORKFLOW_EXECUTED',chain
(root/'p12i-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid,'workflow':{'steps':steps,'python_result':chain}},separators=(',',':'),allow_nan=False)+'\n');print(len(rows),'independent Python positives;',len(invalid),'negative PASS; actual four-step workflow PASS')
