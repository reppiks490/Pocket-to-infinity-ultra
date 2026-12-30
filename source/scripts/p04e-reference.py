import json,sys,math,pathlib
import numpy as np
from scipy.linalg import solve_triangular
from scipy.interpolate import CubicHermiteSpline
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90505);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for n in range(2,13):
 x=rng.normal(size=(n,2));y=rng.normal(size=(2,3));add('linear.kronecker_product',{'left':x.tolist(),'right':y.tolist()},{'matrix':np.kron(x,y).tolist()})
 m=rng.normal(size=(n,3));add('linear.matrix_norms',{'matrix':m.tolist()},{'one':float(np.linalg.norm(m,1)),'infinity':float(np.linalg.norm(m,np.inf)),'frobenius':float(np.linalg.norm(m)),'max_abs':float(np.max(np.abs(m)))})
 for lower in [True,False]:
  m=(np.tril if lower else np.triu)(rng.normal(size=(n,n)));m+=np.diag(np.arange(2,n+2));b=rng.normal(size=n);x=solve_triangular(m,b,lower=lower)
  add('linear.triangular_solve',{'matrix':m.tolist(),'rhs':b.tolist(),'triangle':'lower' if lower else 'upper'},{'solution':x.tolist(),'residual_l2':0})
 x=np.cumsum(rng.uniform(.1,1,n));y=rng.normal(size=n);d=rng.normal(size=n);p=np.linspace(x[0],x[-1],n*2)
 add('numerics.hermite_interpolation',{'knots':x.tolist(),'values':y.tolist(),'derivatives':d.tolist(),'points':p.tolist()},{'values':CubicHermiteSpline(x,y,d)(p).tolist()})
 m=np.zeros((n,n));m[:n//2,n//2:]=rng.uniform(-.1,.1,(n//2,n-n//2));b=rng.normal(size=n);v=rng.normal(size=n);h=.2;steps=5
 states=[(v+t*(m@v+b)+t*t/2*(m@b)).tolist() for t in np.arange(steps+1)*h]
 add('numerics.ode_rk4_linear',{'matrix':m.tolist(),'offset':b.tolist(),'initial':v.tolist(),'step':h,'steps':steps},{'states':states,'final':states[-1]})
 c=rng.uniform(-1,1,n+1);nodes=np.cos(np.pi*np.arange(n+1)/n);v=np.polynomial.polynomial.polyval(nodes,c)
 val=float(sum(c[k]*2/(k+1) for k in range(0,n+1,2)));add('numerics.clenshaw_curtis_samples',{'values':v.tolist()},{'integral':val})
 dims=rng.integers(-5,6,(n,7));powers=rng.integers(-3,4,n);add('units.dimension_product',{'dimensions':dims.tolist(),'powers':powers.tolist()},{'dimensions':(powers@dims).tolist()})
 p=np.cumsum(rng.normal(size=(n,3)),axis=0);s=np.concatenate(([0.],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))));z=np.linspace(0,s[-1],2*n)
 add('geometry.polyline_resample',{'points':p.tolist(),'count':len(z)},{'points':np.stack([np.interp(z,s,p[:,j]) for j in range(3)],axis=1).tolist(),'length':float(s[-1])})
for power in range(9):
 n=2**power;basis=[np.ones(n)/math.sqrt(n)]
 for level in range(power):
  width=n//2**level
  for k in range(2**level):
   row=np.zeros(n);row[k*width:k*width+width//2]=1/math.sqrt(width);row[k*width+width//2:(k+1)*width]=-1/math.sqrt(width);basis.append(row)
 H=np.array(basis);v=rng.normal(size=n);c=H@v
 add('signal.haar_transform',{'values':v.tolist()},{'coefficients':c.tolist()})
 add('signal.haar_inverse',{'coefficients':c.tolist()},{'values':(H.T@c).tolist()})
add('linear.kronecker_product',{'left':np.eye(6).tolist(),'right':np.eye(4).tolist()},{'matrix':np.eye(24).tolist()})
add('geometry.polyline_resample',{'points':[[0,0],[0,0],[1,0],[1,1]],'count':3},{'points':[[0,0],[1,0],[1,1]],'length':2})
n=128;v=np.cos(np.pi*np.arange(n+1)/n)**4;add('numerics.clenshaw_curtis_samples',{'values':v.tolist()},{'integral':.4})
add('numerics.ode_rk4_linear',{'matrix':[[0]],'offset':[1],'initial':[0],'step':.25,'steps':128},{'states':[[i*.25] for i in range(129)],'final':[32]})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y,(x,y)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-10:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]+[
dict(route='linear.matrix_norms',args={'matrix':[[True]]}),
dict(route='linear.triangular_solve',args={'matrix':[[1,0],[0,1e-14]],'rhs':[1,1],'triangle':'lower'}),
dict(route='numerics.hermite_interpolation',args={'knots':[0,0],'values':[1,2],'derivatives':[1,1],'points':[0]}),
dict(route='numerics.ode_rk4_linear',args={'matrix':[[0]],'offset':[0],'initial':[1],'step':1,'steps':129}),
dict(route='signal.haar_transform',args={'values':[1]*257}),
dict(route='units.dimension_product',args={'dimensions':[[1,0,0,0,0,0,0]],'powers':[1.5]}),
dict(route='geometry.polyline_resample',args={'points':[[0,0],[1,1]],'count':257}),
]
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p04e-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
