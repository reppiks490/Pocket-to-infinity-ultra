"""Selected Meridian T113 ordinary numerical data diagnostics, no media, hardware, or network.
Source 2c889032576cbe7e5c26627fe9369b0c37547ad7 signal_lab/sensor.mjs blob db5972f05d2bcc951367ca89e1a646c699054da0.
Python counterpart for four fixed calculation functions with bounded inputs; not live instrument access.
"""
import math
def need(ok):
 if not ok:raise ValueError('Invalid bounded numerical observation input')
def fields(a,keys):
 need(type(a) is dict and set(a)==set(keys))
def number(v,lo,hi):
 need(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi);return float(v)
def integer(v,lo,hi):
 need(type(v) is int and lo<=v<=hi);return v
def seq(v,lo,hi):
 need(type(v) is list and 2<=len(v)<=1024);return [number(x,lo,hi) for x in v]
def times(v):
 t=seq(v,-1e9,1e9);need(all(b-a>=1e-6 for a,b in zip(t,t[1:])));return t
def total(v):
 s=0.
 for x in v:s+=x
 return s
def clock(a):
 fields(a,('times',));t=times(a['times']);d=[b-x for x,b in zip(t,t[1:])]
 avg=(t[-1]-t[0])/len(d);sort=sorted(d);median=(sort[len(d)//2]+sort[(len(d)-1)//2])/2
 jitter=[abs(x/avg-1) for x in d]
 return dict(sampleRate=1/avg,medianStep=median,span=t[-1]-t[0],maxRelativeJitter=max(jitter),rmsRelativeJitter=math.sqrt(total(x*x for x in jitter)/len(d)),uniform=all(x<=.001 for x in jitter),gapAfter=[i for i,v in enumerate(d) if v>1.5*median])
def levels(a):
 fields(a,('values',));x=seq(a['values'],-1e6,1e6);n=len(x);avg=x[0]+total(v-x[0] for v in x)/n;sort=sorted(x)
 def at(p):
  i=(n-1)*p;j=math.floor(i);return sort[j]+(i-j)*(sort[math.ceil(i)]-sort[j])
 rms=math.sqrt(total(v*v for v in x)/n);peak=max(map(abs,x));ac=math.sqrt(total((v-avg)**2 for v in x)/n)
 return dict(samples=n,mean=avg,median=at(.5),p05=at(.05),p95=at(.95),min=sort[0],max=sort[-1],rms=rms,acRms=ac,peakToPeak=sort[-1]-sort[0],crestDefined=rms>0,crestFactor=peak/rms if rms else 0)
def energy(a):
 fields(a,('values','times','maxGap'));x=seq(a['values'],-1e6,1e6);t=times(a['times']);g=number(a['maxGap'],1e-6,2e9);need(len(x)==len(t))
 delivered=returned=covered=excluded=0.
 for i in range(1,len(t)):
  dt=t[i]-t[i-1];p,q=x[i-1],x[i];tol=min(1e-4*g,2*2**-52*max(abs(t[i]),abs(t[i-1]),g))
  if dt>g+tol:excluded+=dt;continue
  covered+=dt
  if p>=0 and q>=0:delivered+=(p+q)*dt/2
  elif p<=0 and q<=0:returned-=(p+q)*dt/2
  else:
   scale=dt/(2*abs(q-p));delivered+=max(p,q)**2*scale;returned+=min(p,q)**2*scale
 need(covered>0)
 return dict(deliveredWh=delivered/3600,returnedWh=returned/3600,netWh=(delivered-returned)/3600,coveredSeconds=covered,excludedSeconds=excluded)
def clipping(a):
 fields(a,('values','low','high','minRun'));x=seq(a['values'],-1e6,1e6);low=number(a['low'],-1e6,1e6);high=number(a['high'],-1e6,1e6);m=integer(a['minRun'],1,1024);need(high>low)
 i=count=0;runs=[]
 while i<len(x):
  rail='low' if x[i]<=low else 'high' if x[i]>=high else None
  if rail is None:i+=1;continue
  start=i
  while i<len(x) and (x[i]<=low if rail=='low' else x[i]>=high):i+=1
  if i-start>=m:count+=i-start;runs.append(dict(rail=rail,start=start,endExclusive=i))
 return dict(runs=runs,affected=count,fraction=count/len(x))
OPERATIONS={'sensor.clock':clock,'sensor.levels':levels,'sensor.energy':energy,'sensor.clipping':clipping}
