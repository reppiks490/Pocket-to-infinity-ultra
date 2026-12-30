"""General-purpose bounded numerical routines, sixth scientific wave."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import scalar,vec,matrix,check,symmetric
NAMES={
'linear.ldlt_factor':['matrix'],
'linear.sylvester_solve':['left','right','target'],
'linear.householder_reflect':['normal','vector'],
'numerics.polynomial_compose':['outer','inner'],
'numerics.newton_divided_differences':['knots','values','points'],
'signal.fir_frequency_response':['coefficients','radians'],
'geometry.circle_from_points':['points'],
'geometry.segment_intersection':['first','second'],
'geometry.project_plane':['normal','point','origin'],
'linear.gershgorin_disks':['matrix'],
}
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def solve(m,b):
 n=len(m);q=[row[:]+[v] for row,v in zip(m,b)];scale=max(abs(x) for row in m for x in row)
 check(scale>0,'Singular linear system')
 for k in range(n):
  i=max(range(k,n),key=lambda i:abs(q[i][k]));check(abs(q[i][k])>1e-12*scale,'Ill-conditioned linear system')
  q[i],q[k]=q[k],q[i]
  for i in range(k+1,n):
   f=q[i][k]/q[k][k]
   for j in range(k+1,n+1):q[i][j]-=f*q[k][j]
 x=[0.]*n
 for i in range(n-1,-1,-1):x[i]=(q[i][-1]-dot(q[i][i+1:n],x[i+1:]))/q[i][i]
 return x
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='linear.ldlt_factor':
   m=matrix(a['matrix'],True);n=len(m);scale=symmetric(m);check(scale>0)
   l=[[float(i==j) for j in range(n)] for i in range(n)];d=[0.]*n
   for i in range(n):
    d[i]=m[i][i]-sum(l[i][k]**2*d[k] for k in range(i));check(d[i]>1e-12*scale,'Positive definite input required')
    for j in range(i+1,n):l[j][i]=(m[j][i]-sum(l[j][k]*l[i][k]*d[k] for k in range(i)))/d[i]
   r={'lower':l,'diagonal':d}
  elif route=='linear.sylvester_solve':
   a0=matrix(a['left'],True);b=matrix(a['right'],True);c=matrix(a['target']);m,n=len(a0),len(b)
   check(m<=4 and n<=4 and len(c)==m and len(c[0])==n)
   k=[[a0[i][u]*float(j==v)+b[v][j]*float(i==u) for u in range(m) for v in range(n)] for i in range(m) for j in range(n)]
   x=solve(k,[v for row in c for v in row]);x=[x[i*n:(i+1)*n] for i in range(m)]
   res=[dot(a0[i],[x[u][j] for u in range(m)])+dot(x[i],[b[v][j] for v in range(n)])-c[i][j] for i in range(m) for j in range(n)]
   r={'solution':x,'residual_l2':math.hypot(*res)}
  elif route=='linear.householder_reflect':
   n=vec(a['normal']);v=vec(a['vector']);check(len(n)==len(v));norm=math.hypot(*n);check(norm>0,'Nonzero normal required')
   n=[x/norm for x in n];d=dot(n,v);r={'vector':[x-2*d*y for x,y in zip(v,n)]}
  elif route=='numerics.polynomial_compose':
   p=vec(a['outer'],33);q=vec(a['inner'],33);check((len(p)-1)*(len(q)-1)<=64,'Output degree bound')
   x=[p[-1]]
   for z in reversed(p[:-1]):
    y=[0.]*(len(x)+len(q)-1)
    for i,u in enumerate(x):
     for j,v in enumerate(q):y[i+j]+=u*v
    y[0]+=z;x=y
   r={'coefficients':x}
  elif route=='numerics.newton_divided_differences':
   x=vec(a['knots'],33);y=vec(a['values'],33);p=vec(a['points']);check(len(x)==len(y))
   check(all(x[i]>x[i-1] and x[i]-x[i-1]>1e-12*max(abs(x[i]),abs(x[i-1])) for i in range(1,len(x))),'Ordered separated knots required')
   check(all(x[0]<=v<=x[-1] for v in p),'Extrapolation disabled')
   n=len(x);d=y[:]
   for j in range(1,n):
    for i in range(n-1,j-1,-1):d[i]=(d[i]-d[i-1])/(x[i]-x[i-j])
   out=[]
   for z in p:
    v=d[-1]
    for i in range(n-2,-1,-1):v=d[i]+(z-x[i])*v
    out.append(v)
   r={'coefficients':d,'values':out}
  elif route=='signal.fir_frequency_response':
   c=vec(a['coefficients']);w=vec(a['radians']);check(all(0<=x<=math.pi for x in w),'Frequency must be within [0,pi] radians/sample')
   re=[sum(v*math.cos(j*z) for j,v in enumerate(c)) for z in w];im=[-sum(v*math.sin(j*z) for j,v in enumerate(c)) for z in w]
   r={'real':re,'imaginary':im,'magnitude':[math.hypot(x,y) for x,y in zip(re,im)]}
  elif route=='geometry.circle_from_points':
   p=matrix(a['points']);check(len(p)==3 and len(p[0])==2)
   u=[p[1][i]-p[0][i] for i in range(2)];v=[p[2][i]-p[0][i] for i in range(2)];s=max(math.hypot(*u),math.hypot(*v));check(s>0 and abs(cross(u,v))>1e-12*s*s,'Collinear or nearly collinear points')
   d=2*cross(u,v);z=[(dot(u,u)*v[1]-dot(v,v)*u[1])/d,(u[0]*dot(v,v)-v[0]*dot(u,u))/d]
   r={'center':[p[0][i]+z[i] for i in range(2)],'radius':math.hypot(*z)}
  elif route=='geometry.segment_intersection':
   p=matrix(a['first']);q=matrix(a['second']);check(len(p)==len(q)==2 and len(p[0])==len(q[0])==2)
   u=[p[1][i]-p[0][i] for i in range(2)];v=[q[1][i]-q[0][i] for i in range(2)];w=[q[0][i]-p[0][i] for i in range(2)]
   nu,nv=math.hypot(*u),math.hypot(*v);check(nu>0 and nv>0,'Nondegenerate segments required')
   d=cross(u,v)
   if abs(d)<=1e-12*nu*nv:
    check(d==0 and abs(cross(w,u))>1e-12*max(math.hypot(*w)*nu,nu*nu),'Collinear or unresolved parallel segments')
    r={'intersects':False,'point':None}
   else:
    t=cross(w,v)/d;s=cross(w,u)/d;inside=0<=t<=1 and 0<=s<=1
    r={'intersects':inside,'point':[p[0][i]+t*u[i] for i in range(2)] if inside else None}
  elif route=='geometry.project_plane':
   n=vec(a['normal'],3,3);p=vec(a['point'],3,3);o=vec(a['origin'],3,3);norm=math.hypot(*n);check(norm>0,'Nonzero normal required')
   n=[x/norm for x in n];d=dot(n,[x-y for x,y in zip(p,o)]);r={'point':[x-d*y for x,y in zip(p,n)],'signed_distance':d}
  elif route=='linear.gershgorin_disks':
   m=matrix(a['matrix'],True);n=len(m);radius=[sum(abs(v) for j,v in enumerate(row) if i!=j) for i,row in enumerate(m)]
   r={'centers':[m[i][i] for i in range(n)],'radii':radius,'real_lower':min(m[i][i]-radius[i] for i in range(n)),'real_upper':max(m[i][i]+radius[i] for i in range(n))}
  else:raise Refused('Unknown scientific operation')
  canonical(r);return r
 except (OverflowError,ZeroDivisionError,ValueError) as e:raise Refused('Numeric result outside safe bounds') from e
