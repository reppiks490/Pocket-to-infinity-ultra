"""Independent exact-rational controls for two offline numerical methods."""
import json,math,random,statistics,sys
from fractions import Fraction as F
from meridian_sensor_ops import OPERATIONS
rng=random.Random(2718); cases=[]
def close(a,b):
 if type(a) in (int,float) and type(b) in (int,float):assert math.isfinite(a) and math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-10),(a,b)
 elif isinstance(a,list) and isinstance(b,list):assert len(a)==len(b);[close(x,y) for x,y in zip(a,b)]
 elif isinstance(a,dict) and isinstance(b,dict):assert a.keys()==b.keys();[close(a[k],b[k]) for k in a]
 else:assert type(a)==type(b) and a==b,(a,b)
def ref_allan(v,rate):
 v=list(map(F,v));levels=[];m=1
 while 2*m<=len(v):
  d=[statistics.mean(v[i+m:i+2*m])-statistics.mean(v[i:i+m]) for i in range(len(v)-2*m+1)]
  levels.append(dict(blockSamples=m,tauSeconds=m/rate,pairs=len(d),deviation=math.sqrt(float(statistics.mean(x*x for x in d)/2))))
  m*=2
 return dict(levels=levels)
def ref_axes(x,y,z):
 a=[list(map(F,c)) for c in (x,y,z)];m=list(map(statistics.mean,a));s=[sum(t*t for t in row) for row in zip(*a)]
 return dict(values=[math.sqrt(float(t)) for t in s],peak=math.sqrt(float(max(s))),peakIndex=s.index(max(s)),vectorRms=math.sqrt(float(statistics.mean(s))),dynamicRms=math.sqrt(float(sum(statistics.pvariance(c) for c in a))),axisMeans=[float(t) for t in m])
def add(route,a,expected=None):
 status='EXECUTED' if expected is not None else 'REFUSED'
 try:r=OPERATIONS[route](a)
 except (ValueError,TypeError,OverflowError):r=None
 assert (r is not None)==(expected is not None),(route,a,r)
 if r is not None:close(r,expected)
 cases.append({'route':route,'arguments':a,'status':status,'result':r})
for _ in range(200):
 n=rng.randint(2,32);x,y,z=([rng.randint(-20,20)/4 for _ in range(n)] for i in range(3));rate=rng.choice([.25,1,4,8,100])
 add('sensor.allan',dict(values=x,sampleRate=rate),ref_allan(x,rate))
 add('sensor.triaxial',dict(x=x,y=y,z=z),ref_axes(x,y,z))
for x,rate in (([4,4,4,4],4),([1,3,2,4,1,3,2,4],4),([999999.75,1000000,999999.5,999999.75],1)):
 add('sensor.allan',dict(values=x,sampleRate=rate),ref_allan(x,rate))
for x,y,z in (([0,3,1],[0,4,0],[1,0,1]),([3,0],[4,5],[0,0]),([5,5],[1,1],[-2,-2]),([1000000,-1000000],[0,0],[1,1])):
 add('sensor.triaxial',dict(x=x,y=y,z=z),ref_axes(x,y,z))
for route,a in [
 ('sensor.allan',{}),('sensor.allan',dict(values=[1],sampleRate=4)),('sensor.allan',dict(values=[1,2],sampleRate=0)),('sensor.allan',dict(values=[1,True],sampleRate=4)),('sensor.allan',dict(values=[1,2],sampleRate=True)),('sensor.allan',dict(values=[1,2],sampleRate=4,extra=0)),('sensor.allan',dict(values=[1,1000001],sampleRate=4)),('sensor.allan',dict(values=[1]*1025,sampleRate=4)),('sensor.allan',dict(values=[1,2],sampleRate=100000001)),
 ('sensor.triaxial',{}),('sensor.triaxial',dict(x=[1,2],y=[1,2,3],z=[2,3])),('sensor.triaxial',dict(x=[1,2],y=[1,2],z=[2,False])),('sensor.triaxial',dict(x=[1,2],y=[1,2],z=[2,3],extra=0)),('sensor.triaxial',dict(x=[1],y=[1],z=[1])),('sensor.triaxial',dict(x=[1,2],y=[1,2],z=[2,-1000001])),('sensor.triaxial',dict(x=[0]*1025,y=[0]*1025,z=[0]*1025))]:add(route,a)
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
