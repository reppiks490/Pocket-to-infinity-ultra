"""Independent numerical fixtures for four selected data diagnostics; synthetic observations only."""
import json,math,random,statistics,sys,itertools
from fractions import Fraction as F
from meridian_sensor_ops import OPERATIONS
rng=random.Random(6134);cases=[]
def close(a,b):
 if type(a) in (int,float) and type(b) in (int,float):assert math.isfinite(a) and math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-10),(a,b)
 elif isinstance(a,list) and isinstance(b,list):assert len(a)==len(b);[close(x,y) for x,y in zip(a,b)]
 elif isinstance(a,dict) and isinstance(b,dict):assert a.keys()==b.keys();[close(a[k],b[k]) for k in a]
 else:assert type(a)==type(b) and a==b,(a,b)
def add(route,a,expected=None):
 status='EXECUTED' if expected is not None else 'REFUSED'
 try:r=OPERATIONS[route](a)
 except (ValueError,TypeError,KeyError,OverflowError):r=None
 assert (r is not None)==(expected is not None),(route,a,r)
 if r is not None:close(r,expected)
 cases.append({'route':route,'arguments':a,'status':status,'result':r})
def ref_clock(t):
 d=[F(b)-F(a) for a,b in zip(t,t[1:])];avg=statistics.mean(d);median=statistics.median(d);jit=[abs(v-avg)/avg for v in d]
 return dict(sampleRate=float(1/avg),medianStep=float(median),span=float(F(t[-1])-F(t[0])),maxRelativeJitter=float(max(jit)),rmsRelativeJitter=math.sqrt(float(statistics.mean(x*x for x in jit))),uniform=all(x<=F(1,1000) for x in jit),gapAfter=[i for i,v in enumerate(d) if v>F(3,2)*median])
def ref_levels(v):
 s=sorted(map(F,v));n=len(s);mean=statistics.mean(s)
 def q(p):
  k=F(n-1)*p;lo=k.numerator//k.denominator;hi=math.ceil(k);return float((1-(k-lo))*s[lo]+(k-lo)*s[hi])
 rms=math.sqrt(float(statistics.mean(x*x for x in s)))
 return dict(samples=n,mean=float(mean),median=float(statistics.median(s)),p05=q(F(1,20)),p95=q(F(19,20)),min=float(s[0]),max=float(s[-1]),rms=rms,acRms=math.sqrt(float(statistics.pvariance(s))),peakToPeak=float(s[-1]-s[0]),crestDefined=rms>0,crestFactor=float(max(map(abs,s)))/rms if rms else 0)
def ref_energy(v,t,g):
 positive=negative=covered=excluded=F(0)
 for p,q,a,b in zip(v,v[1:],t,t[1:]):
  p,q,a,b=map(F,(p,q,a,b));dt=b-a
  if dt>g:excluded+=dt;continue
  covered+=dt
  points=[(a,p),(b,q)]
  if p*q<0:points.insert(1,(a-dt*p/(q-p),F(0)))
  for (s,x),(e,y) in zip(points,points[1:]):
   area=(x+y)*(e-s)/2
   if area>=0:positive+=area
   else:negative-=area
 return dict(deliveredWh=float(positive/3600),returnedWh=float(negative/3600),netWh=float((positive-negative)/3600),coveredSeconds=float(covered),excludedSeconds=float(excluded))
def ref_clip(x,lo,hi,m):
 indices=list(enumerate('low' if a<=lo else 'high' if a>=hi else None for a in x))
 runs=[]
 for k,g in itertools.groupby(indices,key=lambda t:t[1]):
  a=list(g)
  if k and len(a)>=m:runs.append(dict(rail=k,start=a[0][0],endExclusive=a[-1][0]+1))
 n=sum(r['endExclusive']-r['start'] for r in runs);return dict(runs=runs,affected=n,fraction=n/len(x))
for i in range(200):
 n=rng.randint(2,32);t=[rng.randint(-5,5)]
 for _ in range(n-1):t.append(t[-1]+rng.choice([1,1,1,2,4,8]))
 v=[rng.randint(-9,9) for _ in range(n)]
 add('sensor.clock',{'times':t},ref_clock(t))
 add('sensor.levels',{'values':v},ref_levels(v))
 maxgap=rng.choice([2,4,8]);maxgap=max(maxgap,min(b-a for a,b in zip(t,t[1:])))
 add('sensor.energy',{'values':v,'times':t,'maxGap':maxgap},ref_energy(v,t,maxgap))
 lo,hi,m=-3,3,rng.randint(1,4);add('sensor.clipping',{'values':v,'low':lo,'high':hi,'minRun':m},ref_clip(v,lo,hi,m))
add('sensor.levels',{'values':[0,0,0]},ref_levels([0,0,0]))
add('sensor.clock',{'times':[0,.25,.5,.75,1]},ref_clock([0,.25,.5,.75,1]))
add('sensor.energy',{'values':[6,-6],'times':[0,3600],'maxGap':3600},ref_energy([6,-6],[0,3600],3600))
add('sensor.clipping',{'values':[0,3,3,1,-3,-3,-3],'low':-3,'high':3,'minRun':2},ref_clip([0,3,3,1,-3,-3,-3],-3,3,2))
for route,a in [
 ('sensor.clock',{'times':[0,0]}),('sensor.clock',{'times':[1,0]}),('sensor.clock',{'times':[0,1e-9]}),('sensor.clock',{'times':[0,1e10]}),('sensor.clock',{'times':[0,True]}),('sensor.clock',{'times':[0,1],'extra':0}),
 ('sensor.levels',{'values':[1]}),('sensor.levels',{'values':[1,False]}),('sensor.levels',{'values':[1,1e7]}),('sensor.levels',{'values':[0]*1025}),
 ('sensor.energy',{'values':[1,2],'times':[0,1,2],'maxGap':1}),('sensor.energy',{'values':[1,2],'times':[0,5],'maxGap':2}),('sensor.energy',{'values':[1,2],'times':[0,1],'maxGap':0}),
 ('sensor.clipping',{'values':[1,2],'low':3,'high':2,'minRun':1}),('sensor.clipping',{'values':[1,2],'low':1,'high':2,'minRun':0}),('sensor.clipping',{'values':[1,2],'low':1,'high':2,'minRun':True})
 ]+[(r,{}) for r in OPERATIONS]:add(route,a)
if '--standalone' not in sys.argv:
 from pocket_executor import Executor
 e=Executor(http=lambda *a,**k:(_ for _ in ()).throw(AssertionError('network blocked')))
 for c in cases:
  r=e.run(c['route'],c['arguments'],'execute');assert r['status']==c['status'],(c,r)
  if c['status']=='EXECUTED':close(r['result'],c['result'])
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
