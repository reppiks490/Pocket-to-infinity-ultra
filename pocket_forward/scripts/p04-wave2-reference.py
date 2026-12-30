import json, pathlib, sys, math
import numpy as np
from scipy.linalg import solve_banded
from scipy.interpolate import BarycentricInterpolator
from scipy.signal import correlate
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90402)
rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
for n in range(2,13):
  a=rng.integers(-9,10,size=(n,n+2)).astype(float)
  add('linear.pivot_rank',{'matrix':a.tolist(),'relative_tolerance':1e-10},{'rank':int(np.linalg.matrix_rank(a))})
  a[-1]=a[0];add('linear.pivot_rank',{'matrix':a.tolist(),'relative_tolerance':1e-10},{'rank':int(np.linalg.matrix_rank(a))})
  a=rng.normal(size=(n,n));sign,log=np.linalg.slogdet(a)
  add('linear.slogdet',{'matrix':a.tolist(),'relative_tolerance':1e-10},{'sign':float(sign),'log_abs_det':float(log)})
  # Exact singularity and 256-row bounded solver later.
  a[-1]=a[0];add('linear.slogdet',{'matrix':a.tolist(),'relative_tolerance':1e-10},{'sign':0,'log_abs_det':None})
  l=rng.uniform(-1,1,n-1);u=rng.uniform(-1,1,n-1);d=rng.uniform(3,5,n);b=rng.normal(size=n)
  m=np.zeros((3,n));m[0,1:]=u;m[1]=d;m[2,:-1]=l
  add('linear.tridiagonal_solve',{'lower':l.tolist(),'diagonal':d.tolist(),'upper':u.tolist(),'rhs':b.tolist()},{'solution':solve_banded((1,1),m,b).tolist()})
  # Diagonal SPD with two distinct eigenvalues: exact Krylov dimension 2.
  m=np.diag([2.]*(n-1)+[5.]);b=np.arange(1,n+1,dtype=float)
  add('linear.conjugate_gradient',{'matrix':m.tolist(),'rhs':b.tolist(),'relative_tolerance':1e-10,'max_iterations':32},{'solution':np.linalg.solve(m,b).tolist(),'residual_l2':0,'iterations':2})
  c=rng.normal(size=n);poly=np.poly1d(c);anti=poly.integ();lo=-.75;hi=1.25
  add('numerics.polynomial_calculus',{'coefficients':c.tolist(),'lower':lo,'upper':hi},{'derivative':poly.deriv().c.tolist(),'integral':float(anti(hi)-anti(lo))})
  if n<=10:add('numerics.gauss_legendre5',{'coefficients':c.tolist(),'lower':lo,'upper':hi},{'integral':float(anti(hi)-anti(lo))})
  x=np.cos(np.linspace(np.pi,0,n));y=rng.normal(size=n);p=np.linspace(-1,1,n*2)
  add('numerics.barycentric',{'knots':x.tolist(),'values':y.tolist(),'points':p.tolist()},{'values':BarycentricInterpolator(x,y,rng=rng)(p).tolist()})
  p0=n%4+1;truth=rng.normal(size=n);err=rng.normal(size=n);coarse=truth+err;fine=truth+err/2**p0
  add('numerics.richardson',{'coarse':coarse.tolist(),'fine':fine.tolist(),'order':p0},{'extrapolated':truth.tolist(),'estimated_correction':np.abs(err/2**p0).tolist()})
  a=rng.normal(size=(2,2));offs=rng.normal(size=2);q=rng.normal(size=(n,2))
  add('geometry.affine2d',{'matrix':a.tolist(),'offset':offs.tolist(),'points':q.tolist()},{'points':(q@a.T+offs).tolist(),'signed_area_scale':float(np.linalg.det(a))})
  x=rng.normal(size=n);y=rng.normal(size=n);lags=list(range(-n+1,n))
  add('signal.cross_correlation',{'left':x.tolist(),'right':y.tolist(),'max_lag':n-1},{'lags':lags,'correlation':correlate(y,x).tolist()})
# Maximum valid shape control, exact hard edges.
add('linear.tridiagonal_solve',{'lower':[0]*255,'diagonal':[2]*256,'upper':[0]*255,'rhs':[4]*256},{'solution':[2]*256})
add('linear.slogdet',{'matrix':np.diag([1e12]*24).tolist(),'relative_tolerance':1e-10},{'sign':1,'log_abs_det':24*math.log(1e12)})
add('linear.slogdet',{'matrix':[[0]],'relative_tolerance':1e-10},{'sign':0,'log_abs_det':None})
add('linear.conjugate_gradient',{'matrix':[[1]],'rhs':[0],'relative_tolerance':1e-10,'max_iterations':1},{'solution':[0],'residual_l2':0,'iterations':0})
add('numerics.polynomial_calculus',{'coefficients':[2],'lower':-1,'upper':3},{'derivative':[0],'integral':8})
add('signal.cross_correlation',{'left':[1]*256,'right':[1]*256,'max_lag':255},{'lags':list(range(-255,256)),'correlation':[256-abs(k) for k in range(-255,256)]})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
exe=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('external network')))
for row in rows:
 got=exe.run(row['route'],row['args'],'execute');assert got['status']=='EXECUTED',got;match(got['result'],row['expected']);row['python_result']=got['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-10:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]
invalid += [
 dict(route='linear.pivot_rank',args=dict(matrix=[[True]],relative_tolerance=1e-10)),
 dict(route='linear.slogdet',args=dict(matrix=[[1]],relative_tolerance=0)),
 dict(route='linear.tridiagonal_solve',args=dict(lower=[0],diagonal=[1e-20,1],upper=[0],rhs=[1,1])),
 dict(route='linear.conjugate_gradient',args=dict(matrix=[[2,0],[0,5]],rhs=[1,1],relative_tolerance=1e-12,max_iterations=1)),
 dict(route='numerics.barycentric',args=dict(knots=[0,1e-12,1],values=[1,2,3],points=[.5])),
 dict(route='numerics.barycentric',args=dict(knots=[0,1],values=[1,2],points=[2])),
 dict(route='numerics.richardson',args=dict(coarse=[1],fine=[2],order=1.2)),
 dict(route='signal.cross_correlation',args=dict(left=[1]*257,right=[1]*257,max_lag=0)),
 dict(route='geometry.affine2d',args=dict(matrix=[[1,0],[0,1]],offset=[0,0],points=[[1e13,0]])),
 dict(route='numerics.gauss_legendre5',args=dict(coefficients=[1],lower=0,upper=1,extra=1)),
]
for row in invalid:assert exe.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p04-wave2-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print('Independent Python',len(rows),'positive and',len(invalid),'negative, PASS')
