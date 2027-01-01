"""Third scientific wave: bounded, deterministic general numerical routines."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import check,scalar,vec,matrix
NAMES={
'linear.lu_factor':['matrix'],
'linear.condition_1':['matrix'],
'numerics.pchip':['knots','values','points'],
'numerics.finite_difference_weights':['knots','center','derivative_order'],
'numerics.polynomial_division':['dividend','divisor'],
'uncertainty.independent_product':['means','standard_uncertainties'],
'uncertainty.inverse_variance_mean':['values','standard_uncertainties'],
'units.temperature_delta':['value','from_unit','to_unit'],
'geometry.bezier_curve':['control_points','parameters'],
'geometry.triangle_metrics':['sides'],
}
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def lu(m):
 n=len(m);scale=max(abs(v) for r in m for v in r);check(scale>0);p=list(range(n))
 for j in range(n):
  k=max(range(j,n),key=lambda i:abs(m[i][j]));check(abs(m[k][j])>1e-12*scale,'Singular or ill-conditioned pivot')
  m[j],m[k]=m[k],m[j];p[j],p[k]=p[k],p[j]
  for i in range(j+1,n):
   m[i][j]/=m[j][j]
   for l in range(j+1,n):m[i][l]-=m[i][j]*m[j][l]
 return p,m
def finite_poly_mul(c,t):
 q=[0.]*(len(c)+1)
 for j,v in enumerate(c):q[j]-=v*t;q[j+1]+=v
 return q
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route in ('linear.lu_factor','linear.condition_1'):
   m=matrix(a['matrix'],True);n=len(m);norm=max(sum(abs(m[i][j]) for i in range(n)) for j in range(n));p,m=lu(m)
   if route.endswith('lu_factor'):r={'permutation':p,'lower':[[m[i][j] if i>j else float(i==j) for j in range(n)] for i in range(n)],'upper':[[m[i][j] if i<=j else 0. for j in range(n)] for i in range(n)]}
   else:
    sums=[]
    for col in range(n):
     y=[0.]*n;x=[0.]*n
     for i in range(n):y[i]=float(p[i]==col)-dot(m[i][:i],y[:i])
     for i in range(n-1,-1,-1):x[i]=(y[i]-dot(m[i][i+1:],x[i+1:]))/m[i][i]
     sums.append(sum(map(abs,x)))
    r={'condition_1':norm*max(sums)}
  elif route=='numerics.pchip':
   x=vec(a['knots'],128,2);y=vec(a['values'],128,2);z=vec(a['points']);n=len(x)
   check(len(y)==n and all(x[i]>x[i-1] for i in range(1,n)) and all(x[0]<=v<=x[-1] for v in z),'Ordered knots, no extrapolation')
   h=[x[i+1]-x[i] for i in range(n-1)];check(min(h)>1e-12*(x[-1]-x[0]),'Knots too close')
   d=[(y[i+1]-y[i])/h[i] for i in range(n-1)];s=[0.]*n
   def endpoint(h0,h1,d0,d1):
    v=((2*h0+h1)*d0-h0*d1)/(h0+h1)
    if v*d0<=0:return 0.
    if d0*d1<0 and abs(v)>3*abs(d0):return 3*d0
    return v
   if n==2:s=[d[0],d[0]]
   else:
    s[0]=endpoint(h[0],h[1],d[0],d[1]);s[-1]=endpoint(h[-1],h[-2],d[-1],d[-2])
    for i in range(1,n-1):
     if d[i-1]*d[i]>0:
      w1=2*h[i]+h[i-1];w2=h[i]+2*h[i-1];s[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
   out=[]
   for v in z:
    i=next(i for i in range(n-1) if v<=x[i+1]);t=(v-x[i])/h[i]
    out.append((2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h[i]*s[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h[i]*s[i+1])
   r={'values':out}
  elif route=='numerics.finite_difference_weights':
   x=vec(a['knots'],12,2);c=scalar(a['center']);k=scalar(a['derivative_order']);n=len(x)
   check(k==int(k) and 0<=k<=min(4,n-1) and min(x)<=c<=max(x));k=int(k)
   scale=max(abs(v-c) for v in x);check(scale>0);t=[(v-c)/scale for v in x]
   check(all(abs(t[i]-t[j])>1e-5 for i in range(n) for j in range(i)),'Nodes too close')
   weights=[]
   for i,v in enumerate(t):
    poly=[1.];den=1.
    for j,u in enumerate(t):
     if i!=j:poly=finite_poly_mul(poly,u);den*=v-u
    weights.append(poly[k]*math.factorial(k)/den/scale**k)
   r={'weights':weights}
  elif route=='numerics.polynomial_division':
   c=vec(a['dividend'],24);d=vec(a['divisor'],24);check(c[0]!=0 and d[0]!=0)
   if len(c)<len(d):r={'quotient':[0.],'remainder':c}
   else:
    q=[]
    for i in range(len(c)-len(d)+1):
     t=c[i]/d[0];q.append(t)
     for j,u in enumerate(d):c[i+j]-=t*u
    r={'quotient':q,'remainder':c[len(q):] or [0.]}
  elif route in ('uncertainty.independent_product','uncertainty.inverse_variance_mean'):
   x=vec(a['means'] if route.endswith('product') else a['values'],12);u=vec(a['standard_uncertainties'],12);check(len(x)==len(u) and min(u)>=0)
   if route.endswith('product'):
    m=1.;v=0.
    for mu,s in zip(x,u):v=v*(mu*mu+s*s)+m*m*s*s;m*=mu
    r={'mean':m,'standard_uncertainty':math.sqrt(v)}
   else:
    check(min(u)>0);base=min(u);w=[(base/v)**2 for v in u];sw=sum(w)
    r={'mean':dot(x,w)/sw,'standard_uncertainty':base/math.sqrt(sw)}
  elif route=='units.temperature_delta':
   u=a['from_unit'];v=a['to_unit'];sc={'K':1.,'C':1.,'F':5/9}
   check(isinstance(u,str) and isinstance(v,str) and u in sc and v in sc)
   r={'value':scalar(a['value'])*sc[u]/sc[v],'unit':v}
  elif route=='geometry.bezier_curve':
   p=matrix(a['control_points']);check(2<=len(p)<=24 and len(p[0]) in (2,3));t=vec(a['parameters']);check(min(t)>=0 and max(t)<=1)
   out=[]
   for v in t:
    q=[row[:] for row in p]
    while len(q)>1:q=[[(1-v)*a+v*b for a,b in zip(q[i],q[i+1])] for i in range(len(q)-1)]
    out.append(q[0])
   r={'points':out}
  elif route=='geometry.triangle_metrics':
   x=vec(a['sides'],3,3);a,b,c=sorted(x,reverse=True);check(c>0 and c>a-b,'Nondegenerate triangle required')
   area=.25*math.sqrt((a+(b+c))*(c-(a-b))*(c+(a-b))*(a+(b-c)))
   r={'perimeter':a+b+c,'area':area}
  else:raise Refused('Unknown method')
  canonical(r);return r
 except (ArithmeticError,ValueError):raise Refused('Invalid or out-of-range result') from None
