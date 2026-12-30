"""Bounded deterministic fourth scientific wave, standard library only."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import check,scalar,vec,matrix
NAMES={
'linear.matrix_power':['matrix','exponent'],
'linear.matrix_exponential':['matrix'],
'linear.singular_values':['matrix'],
'numerics.romberg_samples':['values','spacing'],
'numerics.chebyshev_approximation':['values','points'],
'signal.dct2':['values'],
'signal.idct2':['coefficients'],
'geometry.point_in_polygon':['vertices','points'],
'uncertainty.affine_interval':['coefficients','lower','upper','offset'],
'physics.parallel_resistance':['resistances_ohm'],
}
def eye(n):return [[float(i==j) for j in range(n)] for i in range(n)]
def mul(a,b):return [[sum(x*y for x,y in zip(r,c)) for c in zip(*b)] for r in a]
def norm(m):return max(sum(map(abs,r)) for r in m)
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='linear.matrix_power':
   m=matrix(a['matrix'],True);k=scalar(a['exponent']);check(int(k)==k and 0<=k<=32);k=int(k);out=eye(len(m))
   while k:
    if k&1:out=mul(out,m)
    k//=2
    if k:m=mul(m,m)
   r={'matrix':out}
  elif route=='linear.matrix_exponential':
   m=matrix(a['matrix'],True);n=len(m);size=norm(m);check(n<=12 and size<=128,'Matrix size/norm limit')
   s=0
   while size>0.5:size/=2;s+=1
   a1=[[v/(2**s) for v in row] for row in m];term=eye(n);out=eye(n)
   for k in range(1,25):
    term=[[v/k for v in row] for row in mul(term,a1)];out=[[x+y for x,y in zip(row,t)] for row,t in zip(out,term)]
   for _ in range(s):out=mul(out,out)
   r={'matrix':out}
  elif route=='linear.singular_values':
   m=matrix(a['matrix']);n=len(m[0]);check(len(m)>=n,'Tall or square matrix required')
   scale=max(abs(v) for row in m for v in row)
   if scale==0:r={'singular_values':[0.]*n}
   else:
    c=[[v/scale for v in col] for col in zip(*m)]
    def dot(x,y):return sum(a*b for a,b in zip(x,y))
    for _ in range(60):
     changed=False
     for i in range(n):
      for j in range(i+1,n):
       aa=dot(c[i],c[i]);bb=dot(c[j],c[j]);ab=dot(c[i],c[j])
       if aa<=1e-28 or bb<=1e-28 or abs(ab)<=1e-12*math.sqrt(aa*bb):continue
       t=(bb-aa)/(2*ab);q=math.copysign(1,t)/(abs(t)+math.hypot(1,t));cs=1/math.hypot(1,q);sn=cs*q
       x,y=c[i],c[j];c[i]=[cs*u-sn*v for u,v in zip(x,y)];c[j]=[sn*u+cs*v for u,v in zip(x,y)];changed=True
     if not changed:break
    else:raise Refused('Singular value iteration did not converge')
    r={'singular_values':sorted([scale*math.hypot(*v) for v in c],reverse=True)}
  elif route=='numerics.romberg_samples':
   y=vec(a['values'],129,3);h=scalar(a['spacing']);n=len(y)-1;check(h>0 and n&(n-1)==0,'Require 2^k+1 uniform samples');k=n.bit_length()-1
   t=[]
   for j in range(k+1):
    stride=2**(k-j);row=[h*stride*(.5*(y[0]+y[-1])+sum(y[stride:n:stride]))]
    for i in range(1,j+1):row.append(row[-1]+(row[-1]-t[-1][i-1])/(4**i-1))
    t.append(row)
   r={'integral':t[-1][-1],'table':t}
  elif route=='numerics.chebyshev_approximation':
   v=vec(a['values'],64);p=vec(a['points']);check(min(p)>=-1 and max(p)<=1);n=len(v)
   c=[2/n*sum(y*math.cos(math.pi*k*(j+.5)/n) for j,y in enumerate(v)) for k in range(n)];c[0]/=2
   r={'coefficients':c,'values':[sum(z*math.cos(k*math.acos(x)) for k,z in enumerate(c)) for x in p]}
  elif route in ('signal.dct2','signal.idct2'):
   v=vec(a['values'] if route=='signal.dct2' else a['coefficients']);n=len(v)
   alpha=lambda k:math.sqrt((1 if k==0 else 2)/n)
   if route=='signal.dct2':r={'coefficients':[alpha(k)*sum(x*math.cos(math.pi*k*(j+.5)/n) for j,x in enumerate(v)) for k in range(n)]}
   else:r={'values':[sum(alpha(k)*x*math.cos(math.pi*k*(j+.5)/n) for k,x in enumerate(v)) for j in range(n)]}
  elif route=='geometry.point_in_polygon':
   v=matrix(a['vertices']);p=matrix(a['points']);check(len(v)>=3 and len(v[0])==len(p[0])==2)
   # Even-odd rule, including self-intersecting outlines; boundary tolerance scaled by edge length.
   def inside(q):
    x,y=q;hit=False
    for i,(ax,ay) in enumerate(v):
     bx,by=v[(i+1)%len(v)];dx,dy=bx-ax,by-ay;size=max(abs(dx),abs(dy));check(size>0,'Repeated adjacent vertices')
     eps=1e-12*size
     cross=(x-ax)*dy-(y-ay)*dx
     if abs(cross)<=eps*size and min(ax,bx)-eps<=x<=max(ax,bx)+eps and min(ay,by)-eps<=y<=max(ay,by)+eps:return 'boundary'
     if (ay>y)!=(by>y) and x<ax+(y-ay)*(bx-ax)/(by-ay):hit=not hit
    return 'inside' if hit else 'outside'
   check(all(v[i]!=v[(i+1)%len(v)] for i in range(len(v))))
   r={'classification':[inside(q) for q in p]}
  elif route=='uncertainty.affine_interval':
   c=vec(a['coefficients']);lo=vec(a['lower']);hi=vec(a['upper']);off=scalar(a['offset']);check(len(c)==len(lo)==len(hi) and all(x<=y for x,y in zip(lo,hi)))
   r={'lower':off+sum(min(c1*x,c1*y) for c1,x,y in zip(c,lo,hi)),'upper':off+sum(max(c1*x,c1*y) for c1,x,y in zip(c,lo,hi))}
  elif route=='physics.parallel_resistance':
   x=vec(a['resistances_ohm']);check(min(x)>0);m=min(x);r={'equivalent_ohm':m/sum(m/v for v in x)}
  else:raise Refused('Unknown scientific computation')
  canonical(r);return r
 except (ArithmeticError,ValueError):raise Refused('Invalid or out-of-range result') from None
