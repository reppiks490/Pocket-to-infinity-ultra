"""Bounded numerical science wave eight; deterministic supplied numeric data only."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import scalar,vec,matrix,check,qr
from p04f_science import solve,dot
NAMES={
'linear.orthogonal_project':['basis','vector'],
'linear.cyclic_tridiagonal_solve':['lower','diagonal','upper','corner_upper','corner_lower','rhs'],
'numerics.gauss_legendre_rule':['order'],
'numerics.legendre_series':['coefficients','points'],
'numerics.ode_backward_euler_linear':['matrix','offset','initial','step','steps'],
'signal.phase_unwrap':['radians'],
'signal.fir_decimate':['values','coefficients','factor'],
'signal.fir_group_delay':['coefficients','radians'],
'geometry.quaternion_slerp':['first','second','fractions'],
'geometry.tetrahedron_metrics':['vertices'],
}
def integer(v,lo,hi):
 x=scalar(v);check(int(x)==x and lo<=x<=hi);return int(x)
def cross(u,v):return [u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
def legendre(n,x):
 a,b=1.,x
 if not n:return a,0.
 for k in range(2,n+1):a,b=b,((2*k-1)*x*b-(k-1)*a)/k
 return b,a
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='linear.orthogonal_project':
   m=matrix(a['basis']);v=vec(a['vector'],64);check(len(v)==len(m))
   q,_=qr(m);coef=[dot(c,v) for c in zip(*q)];p=[dot(row,coef) for row in q];res=[x-y for x,y in zip(v,p)]
   r={'projection':p,'residual':res,'residual_l2':math.hypot(*res)}
  elif route=='linear.cyclic_tridiagonal_solve':
   d=vec(a['diagonal'],24,3);n=len(d);l=vec(a['lower'],23,2);u=vec(a['upper'],23,2);b=vec(a['rhs'],24,3);cu=scalar(a['corner_upper']);cl=scalar(a['corner_lower'])
   check(len(l)==len(u)==n-1 and len(b)==n)
   m=[[d[i] if i==j else l[j] if i==j+1 else u[i] if j==i+1 else cu if i==0 and j==n-1 else cl if j==0 and i==n-1 else 0. for j in range(n)] for i in range(n)]
   x=solve(m,b);r={'solution':x,'residual_l2':math.hypot(*[dot(row,x)-z for row,z in zip(m,b)])}
  elif route=='numerics.gauss_legendre_rule':
   n=integer(a['order'],1,32);nodes=[];weights=[]
   for i in range((n+1)//2):
    x=math.cos(math.pi*(i+.75)/(n+.5))
    for _ in range(32):
     v,p=legendre(n,x);d=n*(p-x*v)/(1-x*x);dx=v/d;x-=dx
     if abs(dx)<=1e-15:break
    else:raise Refused('Quadrature root did not converge')
    if 2*i+1==n:x=0.
    v,p=legendre(n,x);d=n*(p-x*v)/(1-x*x);w=2/((1-x*x)*d*d)
    nodes.append((x,w))
    if 2*i+1!=n:nodes.append((-x,w))
   nodes.sort();r={'nodes':[x for x,w in nodes],'weights':[w for x,w in nodes]}
  elif route=='numerics.legendre_series':
   c=vec(a['coefficients'],65);p=vec(a['points']);check(all(-1<=x<=1 for x in p))
   def evaluate(x):
    v=c[0];prev,cur=1.,x
    if len(c)>1:v+=c[1]*x
    for k in range(2,len(c)):prev,cur=cur,((2*k-1)*x*cur-(k-1)*prev)/k;v+=c[k]*cur
    return v
   r={'values':[evaluate(x) for x in p]}
  elif route=='numerics.ode_backward_euler_linear':
   m=matrix(a['matrix'],True);n=len(m);check(n<=12);b=vec(a['offset'],12);x=vec(a['initial'],12);h=scalar(a['step']);steps=integer(a['steps'],1,128);check(0<h<=10 and n==len(b)==len(x))
   M=[[float(i==j)-h*v for j,v in enumerate(row)] for i,row in enumerate(m)];states=[x[:]]
   for _ in range(steps):x=solve(M,[v+h*q for v,q in zip(x,b)]);states.append(x[:])
   r={'states':states,'final':x}
  elif route=='signal.phase_unwrap':
   v=vec(a['radians']);check(all(abs(x)<=1e6 for x in v),'Phase magnitude bound')
   out=[v[0]];offset=0.
   for i in range(1,len(v)):
    d=v[i]-v[i-1];wrapped=(d+math.pi)%(2*math.pi)-math.pi
    if wrapped==-math.pi and d>0:wrapped=math.pi
    if abs(d)>=math.pi:offset+=wrapped-d
    out.append(v[i]+offset)
   r={'radians':out}
  elif route=='signal.fir_decimate':
   v=vec(a['values']);c=vec(a['coefficients'],128);factor=integer(a['factor'],1,128);indices=list(range(0,len(v),factor))
   r={'values':[sum(c[k]*v[i-k] for k in range(min(i+1,len(c)))) for i in indices],'indices':indices}
  elif route=='signal.fir_group_delay':
   c=vec(a['coefficients'],128);p=vec(a['radians']);check(all(0<=v<=math.pi for v in p));norm=sum(map(abs,c));check(norm>0)
   out=[]
   for x in p:
    re=sum(v*math.cos(k*x) for k,v in enumerate(c));im=-sum(v*math.sin(k*x) for k,v in enumerate(c))
    dr=sum(k*v*math.cos(k*x) for k,v in enumerate(c));di=-sum(k*v*math.sin(k*x) for k,v in enumerate(c));mag=math.hypot(re,im)
    check(mag>1e-10*norm,'Group delay undefined at or near response zero')
    out.append((re/mag)*(dr/mag)+(im/mag)*(di/mag))
   r={'samples':out}
  elif route=='geometry.quaternion_slerp':
   x=vec(a['first'],4,4);y=vec(a['second'],4,4);p=vec(a['fractions']);nx=math.hypot(*x);ny=math.hypot(*y);check(nx>0 and ny>0 and all(0<=v<=1 for v in p))
   x=[v/nx for v in x];y=[v/ny for v in y];d=dot(x,y)
   if d<0:y=[-v for v in y];d=-d
   d=min(1,max(-1,d));theta=math.acos(d);s=math.sin(theta);out=[]
   for t in p:
    if t==0:z=x[:]
    elif t==1:z=y[:]
    elif s<1e-6:z=[(1-t)*u+t*v for u,v in zip(x,y)]
    else:z=[(math.sin((1-t)*theta)*u+math.sin(t*theta)*v)/s for u,v in zip(x,y)]
    norm=math.hypot(*z);out.append([v/norm for v in z])
   r={'quaternions':out}
  elif route=='geometry.tetrahedron_metrics':
   v=matrix(a['vertices']);check(len(v)==4 and len(v[0])==3)
   subtract=lambda p,q:[x-y for x,y in zip(p,q)];u,w,z=[subtract(p,v[0]) for p in v[1:]]
   volume=abs(dot(u,cross(w,z)))/6;area=[]
   for i,j,k in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)]:area.append(math.hypot(*cross(subtract(v[j],v[i]),subtract(v[k],v[i])))/2)
   r={'volume':volume,'face_areas':area,'surface_area':sum(area),'centroid':[sum(c)/4 for c in zip(*v)]}
  else:raise Refused('Unknown science route')
  canonical(r);return r
 except (OverflowError,ZeroDivisionError,ValueError) as e:raise Refused('Numeric result outside safe bounds') from e
