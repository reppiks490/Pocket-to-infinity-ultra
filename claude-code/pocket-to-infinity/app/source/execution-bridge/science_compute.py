"""P04 bounded scientific computation using only the Python standard library.

All calculations are deterministic; no provider, shell, model or network access.
"""
import math
from pocket_executor import Refused, fields, canonical

LIMIT=1e12
EPS=1e-12

def check(ok, message="Invalid scientific input"):
    if not ok: raise Refused(message)

def scalar(x):
    check(type(x) in (int,float) and math.isfinite(x) and abs(x)<=LIMIT)
    return float(x)

def vec(x, n=256, minimum=1):
    check(isinstance(x,list) and minimum<=len(x)<=n)
    return [scalar(v) for v in x]

def matrix(x, square=False):
    check(isinstance(x,list) and 1<=len(x)<=64)
    a=[vec(row,24) for row in x]
    check(all(len(row)==len(a[0]) for row in a))
    check(not square or len(a)==len(a[0]))
    return a

def symmetric(a):
    scale=max(abs(x) for row in a for x in row)
    check(all(abs(a[i][j]-a[j][i])<=EPS*scale for i in range(len(a)) for j in range(i)), "Matrix must be symmetric")
    return scale

def cholesky(a, semidefinite=False):
    scale=symmetric(a)
    n=len(a); l=[[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            v=a[i][j]-sum(l[i][k]*l[j][k] for k in range(j))
            if i==j:
                if semidefinite:
                    check(v>=-EPS*scale,"Covariance must be positive semidefinite")
                    l[i][j]=math.sqrt(max(0.0,v)) if v>0 else 0.0
                else:
                    check(v>EPS*scale,"Matrix is not well-conditioned positive definite")
                    l[i][j]=math.sqrt(v)
            elif l[j][j]:
                l[i][j]=v/l[j][j]
            else:
                check(abs(v)<=EPS*scale,"Covariance must be positive semidefinite")
    return l

def qr(a):
    m,n=len(a),len(a[0]); check(m>=n,"Require rows >= columns")
    q=[[0.0]*n for _ in range(m)]; r=[[0.0]*n for _ in range(n)]
    scale=max(abs(v) for row in a for v in row)
    check(scale>0,"Rank deficient")
    # Modified Gram-Schmidt, second orthogonalization pass for stability.
    for j in range(n):
        v=[row[j] for row in a]
        for _ in range(2):
            for i in range(j):
                d=sum(q[k][i]*v[k] for k in range(m)); r[i][j]+=d
                for k in range(m): v[k]-=d*q[k][i]
        norm=math.hypot(*v); check(norm>EPS*scale,"Rank deficient or ill-conditioned")
        r[j][j]=norm
        for k in range(m): q[k][j]=v[k]/norm
    return q,r

def horner(c,x):
    y=0.0
    for v in c: y=y*x+v
    check(math.isfinite(y),"Polynomial result out of range")
    return y

# SI conversion scale and offset; value_SI = value*scale+offset.
UNITS={
'm':('length',1,0),'cm':('length',.01,0),'mm':('length',.001,0),'km':('length',1000,0),'in':('length',.0254,0),'ft':('length',.3048,0),'mi':('length',1609.344,0),
'kg':('mass',1,0),'g':('mass',.001,0),'mg':('mass',1e-6,0),'lb':('mass',.45359237,0),
's':('time',1,0),'min':('time',60,0),'h':('time',3600,0),
'K':('temperature',1,0),'C':('temperature',1,273.15),'F':('temperature',5/9,273.15-32*5/9),
'Pa':('pressure',1,0),'kPa':('pressure',1000,0),'bar':('pressure',100000,0),'atm':('pressure',101325,0),'psi':('pressure',6894.757293168,0),
'J':('energy',1,0),'kJ':('energy',1000,0),'Wh':('energy',3600,0),'kWh':('energy',3600000,0),
'm/s':('speed',1,0),'km/h':('speed',1/3.6,0),'mph':('speed',.44704,0),
'L':('volume',.001,0),'mL':('volume',1e-6,0),'m3':('volume',1,0),'gal_us':('volume',.003785411784,0),
'W':('power',1,0),'kW':('power',1000,0),'MW':('power',1e6,0),
'N':('force',1,0),'lbf':('force',4.4482216152605,0),
'rad':('angle',1,0),'deg':('angle',math.pi/180,0)}

FIELDS={
 'linear.cholesky':['matrix'], 'linear.qr_factor':['matrix'], 'linear.least_squares':['matrix','rhs'],
 'numerics.simpson':['values','spacing'],'numerics.polynomial_bracket':['coefficients','lower','upper','tolerance'],
 'numerics.cubic_spline':['knots','values','points'],'uncertainty.linear_covariance':['jacobian','covariance'],
 'units.convert':['value','from_unit','to_unit'], 'physics.ideal_gas':['moles','kelvin','volume_m3'],
 'physics.thermal_radiation':['kelvin','ambient_kelvin','emissivity','area_m2'],
 'physics.reynolds':['density_kg_m3','speed_m_s','length_m','viscosity_pa_s'],
 'optics.thin_lens':['focal_m','object_m'],'chemistry.dilution':['stock_mol_l','target_mol_l','final_l'],
 'linear.symmetric_eigen':['matrix']}

def compute(route,args):
    fields(args,FIELDS[route]); a=args
    if route=='linear.cholesky':
        result={'lower':cholesky(matrix(a['matrix'],True))}
    elif route in ('linear.qr_factor','linear.least_squares'):
        mat=matrix(a['matrix']); q,r=qr(mat); m,n=len(mat),len(mat[0])
        if route.endswith('qr_factor'): result={'q':q,'r':r}
        else:
            b=vec(a['rhs'],64); check(len(b)==m)
            c=[sum(q[k][i]*b[k] for k in range(m)) for i in range(n)]
            x=[0.0]*n
            for i in range(n-1,-1,-1): x[i]=(c[i]-sum(r[i][j]*x[j] for j in range(i+1,n)))/r[i][i]
            residual=[sum(u*v for u,v in zip(row,x))-y for row,y in zip(mat,b)]
            result={'solution':x,'residual_l2':math.hypot(*residual)}
    elif route=='linear.symmetric_eigen':
        mat=matrix(a['matrix'],True); scale=symmetric(mat); n=len(mat)
        # Cyclic Jacobi with a sweep bound; eigenvalues only, ascending.
        for _ in range(60):
            if max((abs(mat[i][j]) for i in range(n) for j in range(i)),default=0)<=EPS*scale: break
            for i in range(n):
                for j in range(i+1,n):
                    d=mat[i][j]
                    if abs(d)<=EPS*scale: continue
                    theta=.5*math.atan2(2*d,mat[j][j]-mat[i][i]); c=math.cos(theta); s=math.sin(theta)
                    x,y=mat[i][i],mat[j][j]
                    mat[i][i]=c*c*x-2*s*c*d+s*s*y;mat[j][j]=s*s*x+2*s*c*d+c*c*y
                    mat[i][j]=mat[j][i]=0.0
                    for k in range(n):
                        if k in (i,j): continue
                        x,y=mat[k][i],mat[k][j]
                        mat[k][i]=mat[i][k]=c*x-s*y; mat[k][j]=mat[j][k]=s*x+c*y
        else: check(max((abs(mat[i][j]) for i in range(n) for j in range(i)),default=0)<=EPS*scale,"Eigenvalue solver did not converge")
        result={'eigenvalues':sorted(mat[i][i] for i in range(n))}
    elif route=='numerics.simpson':
        v=vec(a['values'],255,3); h=scalar(a['spacing']); check(h>0 and len(v)%2==1,"Require positive spacing and odd sample count")
        result={'area':h/3*(v[0]+v[-1]+4*sum(v[1:-1:2])+2*sum(v[2:-1:2]))}
    elif route=='numerics.polynomial_bracket':
        c=vec(a['coefficients'],24,2); lo=scalar(a['lower']); hi=scalar(a['upper']); tol=scalar(a['tolerance'])
        check(c[0]!=0 and lo<hi and 1e-12<=tol<=1,"Invalid bracket or tolerance")
        f=horner(c,lo); g=horner(c,hi)
        check(f==0 or g==0 or (f<0)!=(g<0),"Endpoints must bracket a root")
        if f==0: hi=lo
        elif g==0: lo=hi
        else:
            for _ in range(256):
                if hi-lo<=tol: break
                mid=lo+(hi-lo)/2
                check(lo<mid<hi,"Tolerance below floating-point resolution")
                z=horner(c,mid)
                if z==0: lo=hi=mid;break
                if (z<0)==(f<0): lo=mid;f=z
                else: hi=mid
            check(hi-lo<=tol,"Iteration bound reached")
        root=lo+(hi-lo)/2;result={'root':root,'lower':lo,'upper':hi,'residual':horner(c,root)}
    elif route=='numerics.cubic_spline':
        x=vec(a['knots'],128,2); y=vec(a['values'],128,2); p=vec(a['points']); n=len(x)
        check(len(y)==n and all(x[i]<x[i+1] for i in range(n-1)) and all(x[0]<=t<=x[-1] for t in p),"Invalid knots or extrapolation")
        h=[x[i+1]-x[i] for i in range(n-1)]; lo=[0.0]*n; diag=[1.0]*n; up=[0.0]*n; rhs=[0.0]*n
        for i in range(1,n-1):
            lo[i]=h[i-1];diag[i]=2*(h[i-1]+h[i]);up[i]=h[i];rhs[i]=6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])
        for i in range(1,n):
            t=lo[i]/diag[i-1];diag[i]-=t*up[i-1];rhs[i]-=t*rhs[i-1]
        z=[0.0]*n
        for i in range(n-2,0,-1): z[i]=(rhs[i]-up[i]*z[i+1])/diag[i]
        out=[]
        for t in p:
            i=next((i for i in range(n-1) if t<=x[i+1]),n-2); u=(x[i+1]-t)/h[i];v=(t-x[i])/h[i]
            out.append(u*y[i]+v*y[i+1]+((u**3-u)*z[i]+(v**3-v)*z[i+1])*h[i]**2/6)
        result={'values':out}
    elif route=='uncertainty.linear_covariance':
        j=matrix(a['jacobian']); c=matrix(a['covariance'],True); n=len(c)
        check(len(j[0])==n and len(j)<=24,"Wrong Jacobian dimensions")
        l=cholesky(c,True)
        b=[[sum(row[k]*l[k][i] for k in range(n)) for i in range(n)] for row in j]
        out=[[sum(u*v for u,v in zip(p,q)) for q in b] for p in b]
        result={'covariance':out,'standard_uncertainties':[math.sqrt(out[i][i]) for i in range(len(j))]}
    elif route=='units.convert':
        u,v=a['from_unit'],a['to_unit']; check(isinstance(u,str) and isinstance(v,str) and u in UNITS and v in UNITS)
        d,s,o=UNITS[u]; d2,s2,o2=UNITS[v]; check(d==d2,"Incompatible dimensions")
        si=scalar(a['value'])*s+o;check(d!='temperature' or si>=-1e-10,"Below absolute zero")
        if d=='temperature': si=max(0,si)
        result={'value':(si-o2)/s2,'unit':v,'dimension':d}
    else:
        a={k:scalar(v) for k,v in a.items()}
        if route=='physics.ideal_gas':
            n,t,v=a['moles'],a['kelvin'],a['volume_m3'];check(n>=0 and t>0 and v>0)
            result={'pressure_pa':n*8.31446261815324*t/v}
        elif route=='physics.thermal_radiation':
            t,b,e,s=a['kelvin'],a['ambient_kelvin'],a['emissivity'],a['area_m2'];check(t>=0 and b>=0 and 0<=e<=1 and s>=0)
            result={'net_watts':e*5.670374419e-8*s*(t-b)*(t+b)*(t*t+b*b)}
        elif route=='physics.reynolds':
            d,s,l,v=a['density_kg_m3'],a['speed_m_s'],a['length_m'],a['viscosity_pa_s'];check(d>0 and s>=0 and l>0 and v>0)
            result={'reynolds':d*s*l/v}
        elif route=='optics.thin_lens':
            f,o=a['focal_m'],a['object_m'];check(f!=0 and o>0 and abs(o-f)>EPS*max(abs(o),abs(f)),"Singular focus")
            i=f*o/(o-f);result={'image_m':i,'magnification':-i/o}
        elif route=='chemistry.dilution':
            s,t,f=a['stock_mol_l'],a['target_mol_l'],a['final_l'];check(s>0 and 0<=t<=s and f>0)
            stock=t/s*f;result={'stock_l':stock,'diluent_l':f-stock}
        else: raise Refused('Unknown computation')
    canonical(result)
    return result
