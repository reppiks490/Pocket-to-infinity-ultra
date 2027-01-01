"""Bounded scientific wave seven; no arbitrary functions or external I/O."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import scalar,vec,matrix,check,cholesky
from p04f_science import solve,dot
NAMES={
'linear.jacobi_solve':['matrix','rhs','initial','iterations','tolerance'],
'linear.schur_complement':['leading','cross','trailing'],
'linear.cholesky_rank1':['lower','vector','direction'],
'numerics.pade_series':['coefficients','numerator_degree','denominator_degree'],
'numerics.natural_spline_integral':['knots','values'],
'signal.savitzky_golay':['values','window','degree','derivative','spacing'],
'signal.welch_psd':['values','sampling_rate','segment_length','overlap'],
'geometry.triangle_barycentric':['vertices','point'],
'geometry.quaternion_rotate':['quaternion','vector'],
'geometry.aabb_overlap':['first_min','first_max','second_min','second_max'],
}
def integer(x,lo,hi):
 x=scalar(x);check(int(x)==x and lo<=x<=hi);return int(x)
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='linear.jacobi_solve':
   m=matrix(a['matrix'],True);n=len(m);b=vec(a['rhs'],24);x=vec(a['initial'],24);k=integer(a['iterations'],1,256);tol=scalar(a['tolerance']);check(len(b)==len(x)==n and 0<tol<=1)
   check(all(abs(m[i][i])>sum(abs(v) for j,v in enumerate(r) if i!=j) for i,r in enumerate(m)),'Strict diagonal dominance required')
   rscale=max(1,math.hypot(*b));res=math.hypot(*[dot(row,x)-b[i] for i,row in enumerate(m)]);count=0
   while count<k and res>tol*rscale:
    x=[(b[i]-sum(v*x[j] for j,v in enumerate(row) if j!=i))/row[i] for i,row in enumerate(m)]
    count+=1;res=math.hypot(*[dot(row,x)-b[i] for i,row in enumerate(m)])
   r={'solution':x,'iterations':count,'converged':res<=tol*rscale,'residual_l2':res}
  elif route=='linear.schur_complement':
   m=matrix(a['leading'],True);b=matrix(a['cross']);c=matrix(a['trailing'],True);i,j=len(m),len(c);check(len(b)==i and len(b[0])==j and i<=12 and j<=12)
   # Block symmetric matrix [A B; B^T C], leading invertible.
   z=[solve(m,[row[k] for row in b]) for k in range(j)]
   r={'matrix':[[c[p][q]-dot([row[p] for row in b],z[q]) for q in range(j)] for p in range(j)]}
  elif route=='linear.cholesky_rank1':
   l=matrix(a['lower'],True);v=vec(a['vector'],24);n=len(l);direction=a['direction'];check(len(v)==n and direction in ('update','downdate') and all(l[i][i]>0 and all(x==0 for x in l[i][i+1:]) for i in range(n)))
   sign=1 if direction=='update' else -1
   m=[[dot(l[i],l[j])+sign*v[i]*v[j] for j in range(n)] for i in range(n)]
   r={'lower':cholesky(m)}
  elif route=='numerics.pade_series':
   c=vec(a['coefficients'],17);m=integer(a['numerator_degree'],0,8);n=integer(a['denominator_degree'],0,8);check(len(c)==m+n+1)
   q=[1.]+(solve([[c[k-j] if k>=j else 0 for j in range(1,n+1)] for k in range(m+1,m+n+1)],[-c[k] for k in range(m+1,m+n+1)]) if n else [])
   p=[sum(q[j]*c[k-j] for j in range(min(k,n)+1)) for k in range(m+1)]
   r={'numerator':p,'denominator':q}
  elif route=='numerics.natural_spline_integral':
   x=vec(a['knots'],65,2);y=vec(a['values'],65,2);n=len(x);check(n==len(y));h=[x[i+1]-x[i] for i in range(n-1)];check(all(v>1e-12*max(abs(x[i]),abs(x[i+1])) and v>0 for i,v in enumerate(h)))
   d=[2*(h[i-1]+h[i]) for i in range(1,n-1)];rhs=[6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1]) for i in range(1,n-1)]
   for k in range(1,n-2):
    f=h[k]/d[k-1];d[k]-=f*h[k];rhs[k]-=f*rhs[k-1]
   z=[0.]*n
   for k in range(n-3,-1,-1):z[k+1]=(rhs[k]-(h[k+1]*z[k+2] if k<n-3 else 0))/d[k]
   pieces=[h[i]*(y[i]+y[i+1])/2-h[i]**3*(z[i]+z[i+1])/24 for i in range(n-1)]
   r={'integral':sum(pieces),'interval_integrals':pieces}
  elif route=='signal.savitzky_golay':
   x=vec(a['values']);w=integer(a['window'],3,31);p=integer(a['degree'],0,5);d=integer(a['derivative'],0,p);spacing=scalar(a['spacing']);check(w%2==1 and p<w and w<=len(x) and spacing>0)
   half=w//2;t=[(i-half)/half for i in range(w)];V=[[v**j for j in range(p+1)] for v in t];M=[[sum(v[i]*v[j] for v in V) for j in range(p+1)] for i in range(p+1)]
   rhs=[0.]*(p+1);rhs[d]=math.factorial(d)/(half*spacing)**d;coef=solve(M,rhs);weights=[dot(row,coef) for row in V]
   r={'values':[dot(x[i:i+w],weights) for i in range(len(x)-w+1)],'offset':half}
  elif route=='signal.welch_psd':
   x=vec(a['values']);fs=scalar(a['sampling_rate']);n=integer(a['segment_length'],4,128);overlap=integer(a['overlap'],0,n-1);check(fs>0 and n<=len(x));w=[.5-.5*math.cos(2*math.pi*i/n) for i in range(n)];scale=fs*dot(w,w);p=[0.]*(n//2+1);count=0
   for i in range(0,len(x)-n+1,n-overlap):
    y=x[i:i+n];mean=sum(y)/n;z=[(v-mean)*w[j] for j,v in enumerate(y)]
    for k in range(len(p)):
     real=sum(v*math.cos(2*math.pi*k*j/n) for j,v in enumerate(z));imag=sum(v*math.sin(2*math.pi*k*j/n) for j,v in enumerate(z));p[k]+=(real*real+imag*imag)/scale*(1 if k==0 or 2*k==n else 2)
    count+=1
   r={'frequency':[fs*k/n for k in range(len(p))],'psd':[v/count for v in p],'segments':count}
  elif route=='geometry.triangle_barycentric':
   v=matrix(a['vertices']);p=vec(a['point'],2,2);check(len(v)==3 and len(v[0])==2);u=[v[1][i]-v[0][i] for i in range(2)];w=[v[2][i]-v[0][i] for i in range(2)];z=[p[i]-v[0][i] for i in range(2)];det=u[0]*w[1]-u[1]*w[0];check(abs(det)>1e-12*math.hypot(*u)*math.hypot(*w),'Degenerate triangle')
   b=(z[0]*w[1]-z[1]*w[0])/det;c=(u[0]*z[1]-u[1]*z[0])/det;r={'weights':[1-b-c,b,c]}
  elif route=='geometry.quaternion_rotate':
   q=vec(a['quaternion'],4,4);v=vec(a['vector'],3,3);norm=math.hypot(*q);check(norm>0);w,*u=[x/norm for x in q];cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];t=[2*x for x in cross(u,v)];z=cross(u,t);r={'vector':[v[i]+w*t[i]+z[i] for i in range(3)]}
  elif route=='geometry.aabb_overlap':
   p,q,u,v=[vec(a[k],3,2) for k in NAMES[route]];n=len(p);check(len(q)==len(u)==len(v)==n and all(p[i]<=q[i] and u[i]<=v[i] for i in range(n)))
   lo=[max(p[i],u[i]) for i in range(n)];hi=[min(q[i],v[i]) for i in range(n)];intersects=all(lo[i]<=hi[i] for i in range(n));r={'intersects':intersects,'intersection_min':lo if intersects else None,'intersection_max':hi if intersects else None,'measure':math.prod(hi[i]-lo[i] for i in range(n)) if intersects else 0}
  else:raise Refused('Unknown science method')
  canonical(r);return r
 except (OverflowError,ZeroDivisionError,ValueError) as e:raise Refused('Numeric result outside safe bounds') from e
