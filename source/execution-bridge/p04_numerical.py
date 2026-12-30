"""Wave two: deterministic numerical methods; no external evaluation."""
import math
from pocket_executor import Refused, fields, canonical
from science_compute import check, scalar, vec, matrix
NAMES={
 'linear.pivot_rank':['matrix','relative_tolerance'],
 'linear.slogdet':['matrix','relative_tolerance'],
 'linear.tridiagonal_solve':['lower','diagonal','upper','rhs'],
 'linear.conjugate_gradient':['matrix','rhs','relative_tolerance','max_iterations'],
 'numerics.polynomial_calculus':['coefficients','lower','upper'],
 'numerics.barycentric':['knots','values','points'],
 'numerics.richardson':['coarse','fine','order'],
 'numerics.gauss_legendre5':['coefficients','lower','upper'],
 'geometry.affine2d':['matrix','offset','points'],
 'signal.cross_correlation':['left','right','max_lag'],
}
def integer(v,lo,hi):
    x=scalar(v);check(lo<=x<=hi and x==int(x));return int(x)
def tol(v):
    x=scalar(v);check(1e-15<=x<=.01);return x
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def eliminate(m,t):
    scale=max(abs(v) for r in m for v in r)
    if scale==0:return 0,0,0.0
    nr,nc=len(m),len(m[0]);rank=0;sign=1;log=0.0
    for j in range(nc):
        if rank==nr:break
        k=max(range(rank,nr),key=lambda i:abs(m[i][j]));p=m[k][j]
        if abs(p)<=t*scale:continue
        if k!=rank:m[k],m[rank]=m[rank],m[k];sign=-sign
        if p<0:sign=-sign
        log+=math.log(abs(p))
        for i in range(rank+1,nr):
            f=m[i][j]/p
            for l in range(j+1,nc):m[i][l]-=f*m[rank][l]
            m[i][j]=0.
        rank+=1
    return rank,sign,log
def horner(c,x):
    y=0.
    for v in c:y=y*x+v
    return y
def compute(route,a):
    fields(a,NAMES[route])
    try:
        if route in ('linear.pivot_rank','linear.slogdet'):
            m=matrix(a['matrix'],route.endswith('slogdet'));t=tol(a['relative_tolerance'])
            rank,sign,log=eliminate(m,t)
            r={'rank':rank} if route.endswith('pivot_rank') else {'sign':sign,'log_abs_det':log} if rank==len(m) else {'sign':0,'log_abs_det':None}
        elif route=='linear.tridiagonal_solve':
            d=vec(a['diagonal'],256,2);n=len(d);l=vec(a['lower']);u=vec(a['upper']);b=vec(a['rhs'])
            check(len(l)==len(u)==n-1 and len(b)==n,'Invalid dimensions')
            scale=max(map(abs,d+l+u));check(scale>0)
            for i in range(1,n):
                check(abs(d[i-1])>1e-12*scale,'Unstable pivot; no row swaps in Thomas algorithm')
                f=l[i-1]/d[i-1];d[i]-=f*u[i-1];b[i]-=f*b[i-1]
            x=[0.]*n;check(abs(d[-1])>1e-12*scale);x[-1]=b[-1]/d[-1]
            for i in range(n-2,-1,-1):x[i]=(b[i]-u[i]*x[i+1])/d[i]
            r={'solution':x}
        elif route=='linear.conjugate_gradient':
            from science_compute import cholesky
            m=matrix(a['matrix'],True);cholesky(m);n=len(m);b=vec(a['rhs'],24);check(len(b)==n)
            t=tol(a['relative_tolerance']);limit=integer(a['max_iterations'],1,256)
            x=[0.]*n;res=b[:];p=res[:];rr=dot(res,res);bn=math.sqrt(rr);steps=0
            while math.sqrt(rr)>t*bn and steps<limit:
                ap=[dot(row,p) for row in m];den=dot(p,ap);check(den>0)
                alpha=rr/den;x=[v+alpha*q for v,q in zip(x,p)]
                res=[v-alpha*q for v,q in zip(res,ap)];new=dot(res,res);p=[v+new/rr*q for v,q in zip(res,p)];rr=new;steps+=1
            actual=math.hypot(*[dot(row,x)-y for row,y in zip(m,b)])
            check(actual<=t*bn,'Requested relative residual not reached')
            r={'solution':x,'residual_l2':actual,'iterations':steps}
        elif route in ('numerics.polynomial_calculus','numerics.gauss_legendre5'):
            c=vec(a['coefficients'],24);lo=scalar(a['lower']);hi=scalar(a['upper']);check(lo<hi)
            if route.endswith('calculus'):
                n=len(c)-1;anti=[v/(n-i+1) for i,v in enumerate(c)]+[0.]
                r={'derivative':[v*(n-i) for i,v in enumerate(c[:-1])] or [0.],'integral':horner(anti,hi)-horner(anti,lo)}
            else:
                check(len(c)<=10,'Five-point rule only exact through degree 9')
                nodes=[0.,.5384693101056831,-.5384693101056831,.9061798459386640,-.9061798459386640];w=[.5688888888888889,.4786286704993665,.4786286704993665,.2369268850561891,.2369268850561891]
                mid=(lo+hi)/2;h=(hi-lo)/2;r={'integral':h*sum(wi*horner(c,mid+h*ni) for wi,ni in zip(w,nodes))}
        elif route=='numerics.barycentric':
            x=vec(a['knots'],24,2);y=vec(a['values'],24,2);p=vec(a['points']);check(len(x)==len(y))
            check(all(x[i]>x[i-1] for i in range(1,len(x))) and all(x[0]<=z<=x[-1] for z in p),'Knots must increase, no extrapolation')
            span=x[-1]-x[0];x0=x[0];t=[(v-x0)/span for v in x]
            check(min(t[i]-t[i-1] for i in range(1,len(t)))>1e-9,'Knots too close')
            w=[1/math.prod(v-u for j,u in enumerate(t) if i!=j) for i,v in enumerate(t)]
            out=[]
            for z in p:
                if z in x:out.append(y[x.index(z)]);continue
                zz=(z-x0)/span
                v=[wi/(zz-ti) for wi,ti in zip(w,t)];den=sum(v);check(abs(den)>1e-13*sum(map(abs,v)),'Ill-conditioned evaluation')
                out.append(dot(v,y)/den)
            r={'values':out}
        elif route=='numerics.richardson':
            c=vec(a['coarse']);f=vec(a['fine']);check(len(c)==len(f));p=integer(a['order'],1,16);k=2**p-1
            r={'extrapolated':[v+(v-u)/k for u,v in zip(c,f)],'estimated_correction':[abs(v-u)/k for u,v in zip(c,f)]}
        elif route=='geometry.affine2d':
            m=matrix(a['matrix']);o=vec(a['offset'],2,2);p=matrix(a['points']);check(len(m)==2 and len(m[0])==len(p[0])==2)
            r={'points':[[dot(row,q)+off for row,off in zip(m,o)] for q in p],'signed_area_scale':m[0][0]*m[1][1]-m[0][1]*m[1][0]}
        elif route=='signal.cross_correlation':
            x=vec(a['left']);y=vec(a['right']);l=integer(a['max_lag'],0,255);check(len(x)==len(y) and l<len(x))
            r={'lags':list(range(-l,l+1)),'correlation':[sum(x[i]*y[i+k] for i in range(max(0,-k),min(len(x),len(x)-k))) for k in range(-l,l+1)]}
        else:raise Refused('Unknown route')
        canonical(r);return r
    except (ValueError,ArithmeticError):raise Refused('Invalid or out-of-range result') from None
