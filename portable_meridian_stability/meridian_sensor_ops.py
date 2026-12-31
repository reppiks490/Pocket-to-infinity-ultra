"""Selected Meridian T113 ordinary numerical data diagnostics, no media, hardware, or network.
Source 2c889032576cbe7e5c26627fe9369b0c37547ad7 signal_lab/sensor.mjs blob db5972f05d2bcc951367ca89e1a646c699054da0.
Python counterpart for two fixed calculation functions with bounded inputs; not live instrument access.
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
# Two more reviewed T113 numeric-only methods; no live observations or control.
def allan(a):
 fields(a,('values','sampleRate'));x=seq(a['values'],-1e6,1e6);rate=number(a['sampleRate'],1e-6,1e8)
 levels=[];m=1
 while 2*m<=len(x):
  n=len(x)-2*m+1
  # Sum paired signed values without first losing residuals in a large prefix.
  differences=[math.fsum(v for j in range(m) for v in (x[i+m+j],-x[i+j]))/m for i in range(n)]
  levels.append(dict(blockSamples=m,tauSeconds=m/rate,pairs=n,deviation=math.hypot(*differences)/math.sqrt(2*n)))
  m*=2
 return dict(levels=levels)

def triaxial(a):
 fields(a,('x','y','z'));axes=[seq(a[k],-1e6,1e6) for k in ('x','y','z')];n=len(axes[0]);need(all(len(t)==n for t in axes))
 squares=[total(v*v for v in row) for row in zip(*axes)]
 means=[v[0]+total(t-v[0] for t in v)/n for v in axes]
 peak=max(squares)
 return dict(values=[math.sqrt(t) for t in squares],peak=math.sqrt(peak),peakIndex=squares.index(peak),vectorRms=math.sqrt(total(squares)/n),dynamicRms=math.sqrt(total(total((t-m)**2 for t in v) for v,m in zip(axes,means))/n),axisMeans=means)
OPERATIONS={'sensor.allan':allan,'sensor.triaxial':triaxial}
