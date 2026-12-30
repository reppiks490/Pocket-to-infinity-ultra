"""Independent numpy/SciPy reference generation for P04; runtime itself needs no extras."""
import json, math, sys, pathlib
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(2404)
rows=[]
def add(route,args,expected):
    rows.append(dict(route=route,args=args,expected=expected))
for n in range(1,13):
    x=rng.normal(size=(n,n));a=x@x.T+np.eye(n)*.25
    add('linear.cholesky',{'matrix':a.tolist()},{'lower':np.linalg.cholesky(a).tolist()})
    add('linear.symmetric_eigen',{'matrix':a.tolist()},{'eigenvalues':np.linalg.eigvalsh(a).tolist()})
    b=rng.normal(size=(n+4,n));y=rng.normal(size=n+4)
    q,r=np.linalg.qr(b); signs=np.sign(np.diag(r));q=q*signs;r=signs[:,None]*r
    add('linear.qr_factor',{'matrix':b.tolist()},{'q':q.tolist(),'r':r.tolist()})
    s=np.linalg.lstsq(b,y,rcond=None)[0]
    add('linear.least_squares',{'matrix':b.tolist(),'rhs':y.tolist()},{'solution':s.tolist(),'residual_l2':float(np.linalg.norm(b@s-y))})
    j=rng.normal(size=(3,n));o=j@a@j.T
    add('uncertainty.linear_covariance',{'jacobian':j.tolist(),'covariance':a.tolist()},{'covariance':o.tolist(),'standard_uncertainties':np.sqrt(np.diag(o)).tolist()})
# Semidefinite and precision controls
add('uncertainty.linear_covariance',{'jacobian':[[1,1]],'covariance':[[1,1],[1,1]]},{'covariance':[[4]],'standard_uncertainties':[2]})
add('uncertainty.linear_covariance',{'jacobian':[[1,0]],'covariance':[[1e-14,0],[0,1]]},{'covariance':[[1e-14]],'standard_uncertainties':[1e-7]})
# Exact cubic antiderivative and linear natural splines; no SciPy needed.
for n in (3,5,11,51,255):
    h=.25;x=np.arange(n)*h
    add('numerics.simpson',{'values':(2*x**3-3*x+4).tolist(),'spacing':h},{'area':float(.5*x[-1]**4-1.5*x[-1]**2+4*x[-1])})
for n in range(2,13):
    x=np.sort(rng.uniform(-5,5,n));p=np.linspace(x[0],x[-1],n*2)
    add('numerics.cubic_spline',{'knots':x.tolist(),'values':(3*x+4).tolist(),'points':p.tolist()},{'values':(3*p+4).tolist()})
# Explicit dimensional equivalences and absolute zero.
for a,b,x,y,d in [('km','m',1,1000,'length'),('in','cm',1,2.54,'length'),('lb','kg',1,.45359237,'mass'),('atm','Pa',1,101325,'pressure'),('kWh','J',1,3600000,'energy'),('F','K',-459.67,0,'temperature'),('C','F',100,212,'temperature'),('m/s','km/h',1,3.6,'speed'),('gal_us','L',1,3.785411784,'volume')]:
    add('units.convert',{'value':x,'from_unit':a,'to_unit':b},{'value':y,'unit':b,'dimension':d})
# Boundary maximum matrices, stable spectra and bounded output.
n=24;a=np.diag(np.linspace(1,24,n));add('linear.symmetric_eigen',{'matrix':a.tolist()},{'eigenvalues':list(range(1,n+1))})
add('linear.cholesky',{'matrix':a.tolist()},{'lower':np.sqrt(a).tolist()})
def compare(x,y):
    if isinstance(y,dict): assert set(x)==set(y); [compare(x[k],v) for k,v in y.items()]
    elif isinstance(y,list): assert len(x)==len(y);[compare(a,b) for a,b in zip(x,y)]
    elif isinstance(y,(int,float)): assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
    else: assert x==y,(x,y)
exe=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network access')))
for row in rows:
    got=exe.run(row['route'],row['args'],'execute');assert got['status']=='EXECUTED',got
    compare(got['result'],row['expected']);row['python_result']=got['result']
invalid=[
('units.convert',{'value':-1,'from_unit':'K','to_unit':'C'}),
('units.convert',{'value':1,'from_unit':'__proto__','to_unit':'m'}),
('units.convert',{'value':True,'from_unit':'m','to_unit':'cm'}),
('linear.cholesky',{'matrix':[[1,0],[0,1e-20]]}),
('linear.qr_factor',{'matrix':[[1,2,3]]}),
('linear.symmetric_eigen',{'matrix':[[1,0,0],[0,1,0]]}),
('uncertainty.linear_covariance',{'jacobian':[[1,1]],'covariance':[[0,1],[1,1]]}),
('numerics.polynomial_bracket',{'coefficients':[1,0,-2],'lower':0,'upper':2,'tolerance':0}),
('numerics.simpson',{'values':[1,2,3],'spacing':-1}),
('numerics.cubic_spline',{'knots':[0,0,2],'values':[1,2,3],'points':[1]}),
('physics.thermal_radiation',{'kelvin':300,'ambient_kelvin':200,'emissivity':-1,'area_m2':1})]
for r,a in invalid:
    got=exe.run(r,a,'execute');assert got['status']=='REFUSED',got
out={'numpy_version':np.__version__,'valid':rows,'invalid':[dict(route=r,args=a) for r,a in invalid]}
(root/'p04-independent-references.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False))
print(f'Independent references: {len(rows)} Python positive + {len(invalid)} negative, PASS')
