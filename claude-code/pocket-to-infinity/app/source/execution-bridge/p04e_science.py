"""Bounded dependency-free numerical computations, fifth science wave."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import check,scalar,vec,matrix
NAMES={
'linear.kronecker_product':['left','right'],
'linear.matrix_norms':['matrix'],
'linear.triangular_solve':['matrix','rhs','triangle'],
'numerics.hermite_interpolation':['knots','values','derivatives','points'],
'numerics.ode_rk4_linear':['matrix','offset','initial','step','steps'],
'numerics.clenshaw_curtis_samples':['values'],
'signal.haar_transform':['values'],
'signal.haar_inverse':['coefficients'],
'units.dimension_product':['dimensions','powers'],
'geometry.polyline_resample':['points','count'],
}
def integer(v,lo,hi):
 v=scalar(v);check(lo<=v<=hi and int(v)==v);return int(v)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='linear.kronecker_product':
   x=matrix(a['left']);y=matrix(a['right']);check(len(x)*len(y)<=24 and len(x[0])*len(y[0])<=24,'Output matrix bound')
   r={'matrix':[[u*v for u in row for v in yr] for row in x for yr in y]}
  elif route=='linear.matrix_norms':
   m=matrix(a['matrix']);r={'one':max(sum(map(abs,c)) for c in zip(*m)),'infinity':max(sum(map(abs,r)) for r in m),'frobenius':math.hypot(*(x for row in m for x in row)),'max_abs':max(abs(x) for row in m for x in row)}
  elif route=='linear.triangular_solve':
   m=matrix(a['matrix'],True);n=len(m);b=vec(a['rhs'],24);t=a['triangle'];check(t in ('lower','upper') and len(b)==n)
   scale=max(abs(v) for row in m for v in row);check(scale>0 and all(abs(m[i][i])>1e-12*scale for i in range(n)),'Unstable pivot')
   lower=t=='lower';check(all(m[i][j]==0 for i in range(n) for j in range(n) if (j>i if lower else j<i)),'Matrix not triangular')
   x=[0.]*n
   for i in (range(n) if lower else range(n-1,-1,-1)):
    x[i]=(b[i]-sum(m[i][j]*x[j] for j in (range(i) if lower else range(i+1,n))))/m[i][i]
   r={'solution':x,'residual_l2':math.hypot(*[dot(row,x)-z for row,z in zip(m,b)])}
  elif route=='numerics.hermite_interpolation':
   x=vec(a['knots'],128,2);y=vec(a['values'],128,2);d=vec(a['derivatives'],128,2);p=vec(a['points']);n=len(x)
   check(len(y)==len(d)==n and all(x[i]>x[i-1] for i in range(1,n)) and all(x[0]<=v<=x[-1] for v in p),'Ordered knots, no extrapolation')
   out=[]
   for z in p:
    i=next(i for i in range(n-1) if z<=x[i+1]);h=x[i+1]-x[i];t=(z-x[i])/h
    out.append((2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h*d[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h*d[i+1])
   r={'values':out}
  elif route=='numerics.ode_rk4_linear':
   m=matrix(a['matrix'],True);n=len(m);check(n<=12);b=vec(a['offset'],12);x=vec(a['initial'],12);check(len(b)==len(x)==n)
   h=scalar(a['step']);check(0<abs(h)<=10);steps=integer(a['steps'],1,128)
   # Conservative explicit RK bound; not a global accuracy certificate.
   check(abs(h)*max(sum(map(abs,row)) for row in m)<=1,'Step times matrix infinity norm exceeds 1')
   def f(q):return [dot(row,q)+v for row,v in zip(m,b)]
   def shift(q,k,scale):return [x+scale*y for x,y in zip(q,k)]
   states=[x[:]]
   for _ in range(steps):
    k1=f(x);k2=f(shift(x,k1,h/2));k3=f(shift(x,k2,h/2));k4=f(shift(x,k3,h))
    x=[v+h/6*(w+2*y+2*z+t) for v,w,y,z,t in zip(x,k1,k2,k3,k4)];states.append(x[:])
   r={'states':states,'final':x}
  elif route=='numerics.clenshaw_curtis_samples':
   v=vec(a['values'],129,2);n=len(v)-1
   c=[2/n*(.5*v[0]+sum(v[j]*math.cos(math.pi*k*j/n) for j in range(1,n))+.5*v[-1]*(-1)**k) for k in range(n+1)];c[0]/=2;c[-1]/=2
   r={'integral':sum(c[k]*2/(1-k*k) for k in range(0,n+1,2))}
  elif route in ('signal.haar_transform','signal.haar_inverse'):
   v=vec(a['values'] if route.endswith('transform') else a['coefficients']);n=len(v);check(n&(n-1)==0,'Power-of-two length required');scale=math.sqrt(2)
   if route.endswith('transform'):
    levels=[]
    while len(v)>1:
     levels.append([(v[i]-v[i+1])/scale for i in range(0,len(v),2)]);v=[(v[i]+v[i+1])/scale for i in range(0,len(v),2)]
    r={'coefficients':v+[x for level in reversed(levels) for x in level]}
   else:
    out=v[:1];pos=1
    while pos<n:
     q=[]
     for x,y in zip(out,v[pos:pos+len(out)]):q.extend([(x+y)/scale,(x-y)/scale])
     out=q;pos*=2
    r={'values':out}
  elif route=='units.dimension_product':
   d=matrix(a['dimensions']);p=vec(a['powers'],64);check(len(p)==len(d) and len(d[0])==7)
   d=[[integer(v,-16,16) for v in row] for row in d];p=[integer(v,-16,16) for v in p]
   r={'dimensions':[sum(row[j]*v for row,v in zip(d,p)) for j in range(7)]}
  elif route=='geometry.polyline_resample':
   p=matrix(a['points']);check(len(p)>=2 and len(p[0]) in (2,3));n=integer(a['count'],2,256)
   q=[p[0]];cum=[0.]
   for row in p[1:]:
    distance=math.dist(row,q[-1])
    if distance>0:q.append(row);cum.append(cum[-1]+distance)
   total=cum[-1];check(total>0,'Zero-length polyline');out=[q[0]]
   i=0
   for k in range(1,n-1):
    d=total*k/(n-1)
    while i<len(q)-2 and d>cum[i+1]:i+=1
    t=(d-cum[i])/(cum[i+1]-cum[i]);out.append([x+t*(y-x) for x,y in zip(q[i],q[i+1])])
   out.append(q[-1]);r={'points':out,'length':total}
  else:raise Refused('Unknown method')
  canonical(r);return r
 except (ArithmeticError,ValueError):raise Refused('Invalid or out-of-range result') from None
