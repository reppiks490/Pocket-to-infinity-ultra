import pathlib,sys,json,math,itertools,random
from fractions import Fraction as F
from scipy.stats import rankdata
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1205);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
for n in range(2,13):
 for trial in range(4):
  d=[rng.randrange(-4,5) for _ in range(n)];nz=[x for x in d if x];rank=rankdata(list(map(abs,nz))) if nz else [];plus=sum(r for r,x in zip(rank,nz) if x>0);total=sum(rank);m=min(plus,total-plus)
  count=sum(min(s,total-s)<=m for s in (sum(r for r,b in zip(rank,bits) if b) for bits in itertools.product([False,True],repeat=len(nz))))
  add('stats.wilcoxon_signed_rank_exact',{'x':d,'y':[0]*n},{'positive_rank_sum':float(plus),'negative_rank_sum':float(total-plus),'statistic':float(m),'nonzero_pairs':len(nz),'zero_pairs':n-len(nz),'p_value':count/2**len(nz)})
  v=[0]+[1]+[rng.randrange(2) for _ in range(n-2)];rng.shuffle(v);p=sum(v);z=n-p;runs=lambda v:1+sum(a!=b for a,b in zip(v,v[1:]));r=runs(v);dist=[runs(x) for x in itertools.product([0,1],repeat=n) if sum(x)==p]
  add('stats.runs_test_exact',{'sequence':v},{'runs':r,'ones':p,'zeros':z,'expected_runs':1+2*p*z/n,'p_value':min(1,2*min(sum(x<=r for x in dist),sum(x>=r for x in dist))/len(dist))})
  t=[rng.randrange(0,6) for _ in range(n)];ev=[rng.randrange(2) for _ in t];curve=[];surv=F(1);g=F(0);median=None
  for time in sorted(set(t)):
   risk=sum(x>=time for x in t);events=sum(x==time and y for x,y in zip(t,ev));censored=sum(x==time and not y for x,y in zip(t,ev));surv*=F(risk-events,risk)
   if events and risk>events:g+=F(events,risk*(risk-events))
   if median is None and 2*surv<=1:median=time
   curve.append(dict(time=time,at_risk=risk,events=events,censored=censored,survival=float(surv),greenwood_se=float(surv)*math.sqrt(float(g)) if surv else None))
  add('stats.kaplan_meier',{'times':t,'events':ev},{'curve':curve,'median_survival':median,'count':n})
  y=[rng.uniform(-3,3) for _ in range(n)];med=[rng.uniform(-2,2) for _ in y];q=[.1,.3,.7];lo=[[x-w for x in med] for w in [3,2,1]];hi=[[x+w for x in med] for w in [3,2,1]]
  # Independent quantile pinball representation: WIS = 2 times average pinball across 2K+1 quantiles.
  def pin(y,p,t):return max(t*(y-p),(t-1)*(y-p))
  score=[2*sum([pin(v,m,.5)]+[pin(v,lo[k][j],a/2)+pin(v,hi[k][j],1-a/2) for k,a in enumerate(q)])/(2*len(q)+1) for j,(v,m) in enumerate(zip(y,med))]
  add('forecast.weighted_interval_score',{'actual':y,'median':med,'alphas':q,'lower':lo,'upper':hi},{'mean_score':sum(score)/n,'scores':score,'count':n,'interval_levels':len(q)})
# Independent exact extreme cases.
add('stats.wilcoxon_signed_rank_exact',{'x':[1]*40,'y':[0]*40},{'positive_rank_sum':820,'negative_rank_sum':0,'statistic':0,'nonzero_pairs':40,'zero_pairs':0,'p_value':2**-39})
add('stats.runs_test_exact',{'sequence':[0]*20+[1]*20},{'runs':2,'ones':20,'zeros':20,'expected_runs':21,'p_value':4/math.comb(40,20)})
add('stats.kaplan_meier',{'times':[0]*256,'events':[0]*256},{'curve':[dict(time=0,at_risk=256,events=0,censored=256,survival=1,greenwood_se=0)],'median_survival':None,'count':256})
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-4:]
for c in cases:add(c['route'],c['args'],c['expected']);invalid.append(dict(route=c['route'],args=c['invalid']))
for route,args in [('stats.wilcoxon_signed_rank_exact',{'x':[1]*41,'y':[0]*41}),('stats.wilcoxon_signed_rank_exact',{'x':[True],'y':[0]}),('stats.runs_test_exact',{'sequence':[0,2,1]}),('stats.kaplan_meier',{'times':[1,2],'events':[1]}),('stats.kaplan_meier',{'times':[1],'events':[2]}),('forecast.weighted_interval_score',{'actual':[1],'median':[1],'alphas':[.2,.6],'lower':[[0],[-1]],'upper':[[2],[2]]})]:invalid.append(dict(route=route,args=args))
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p12e-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
