import sys,json,pathlib,math
import numpy as np
from scipy.linalg import lu
from scipy.interpolate import PchipInterpolator
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90403);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for n in range(2,13):
 m=rng.normal(size=(n,n));p,l,u=lu(m)
 add('linear.lu_factor',{'matrix':m.tolist()},{'permutation':np.argmax(p.T,axis=1).tolist(),'lower':l.tolist(),'upper':u.tolist()})
 add('linear.condition_1',{'matrix':m.tolist()},{'condition_1':float(np.linalg.cond(m,1))})
 x=np.cumsum(rng.uniform(.1,1,n));y=rng.normal(size=n);z=np.linspace(x[0],x[-1],2*n)
 add('numerics.pchip',{'knots':x.tolist(),'values':y.tolist(),'points':z.tolist()},{'values':PchipInterpolator(x,y)(z).tolist()})
 x=np.linspace(-1,1,n);k=min(n-1,3);v=np.vstack([x**j for j in range(n)]);b=np.zeros(n);b[k]=math.factorial(k)
 add('numerics.finite_difference_weights',{'knots':x.tolist(),'center':0,'derivative_order':k},{'weights':np.linalg.solve(v,b).tolist()})
 c=rng.integers(1,8,size=n);d=np.array([1.,2.]);q,r=np.polydiv(c,d)
 add('numerics.polynomial_division',{'dividend':c.tolist(),'divisor':d.tolist()},{'quotient':q.tolist(),'remainder':[float(r[-1])]})
 a=rng.normal(size=n);u=rng.uniform(.1,1,n);mean=float(np.prod(a));var=float(np.prod(a*a+u*u)-mean**2)
 add('uncertainty.independent_product',{'means':a.tolist(),'standard_uncertainties':u.tolist()},{'mean':mean,'standard_uncertainty':math.sqrt(var)})
 w=1/u**2
 add('uncertainty.inverse_variance_mean',{'values':a.tolist(),'standard_uncertainties':u.tolist()},{'mean':float(np.average(a,weights=w)),'standard_uncertainty':float(1/np.sqrt(w.sum()))})
 p=rng.normal(size=(n,3));t=np.linspace(0,1,n*2);out=np.array([sum(math.comb(n-1,j)*(1-v)**(n-1-j)*v**j*p[j] for j in range(n)) for v in t])
 add('geometry.bezier_curve',{'control_points':p.tolist(),'parameters':t.tolist()},{'points':out.tolist()})
 a,b=map(float,rng.uniform(.1,10,2));c=math.hypot(a,b)
 add('geometry.triangle_metrics',{'sides':[a,b,c]},{'area':a*b/2,'perimeter':a+b+c})
for v in [-40,0,1,18,100]:
 add('units.temperature_delta',{'value':v,'from_unit':'F','to_unit':'K'},{'value':v*5/9,'unit':'K'})
 add('units.temperature_delta',{'value':v,'from_unit':'C','to_unit':'F'},{'value':v*1.8,'unit':'F'})
# Max bounded shapes and edge controls.
add('linear.condition_1',{'matrix':np.diag(np.arange(1,25)).tolist()},{'condition_1':24})
x=np.arange(128);z=np.linspace(0,127,256);add('numerics.pchip',{'knots':x.tolist(),'values':(2*x+1).tolist(),'points':z.tolist()},{'values':(2*z+1).tolist()})
add('uncertainty.independent_product',{'means':[0,2],'standard_uncertainties':[1,0]},{'mean':0,'standard_uncertainty':2})
add('geometry.triangle_metrics',{'sides':[1e12,1e12,1]},{'perimeter':2e12+1,'area':.25*math.sqrt((2e12+1)*1*1*(2e12-1))})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y,(x,y)
exe=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('unexpected network')))
for row in rows:
 r=exe.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-10:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]+[
dict(route='linear.lu_factor',args={'matrix':[[1,0],[0,1e-14]]}),
dict(route='numerics.pchip',args={'knots':[0,1],'values':[0,1],'points':[2]}),
dict(route='numerics.finite_difference_weights',args={'knots':[0,1e-6,1],'center':0,'derivative_order':1}),
dict(route='numerics.finite_difference_weights',args={'knots':[0,1],'center':0,'derivative_order':2}),
dict(route='units.temperature_delta',args={'value':1,'from_unit':'__proto__','to_unit':'C'}),
dict(route='geometry.bezier_curve',args={'control_points':[[0,0]]*25,'parameters':[.5]}),
dict(route='uncertainty.inverse_variance_mean',args={'values':[1],'standard_uncertainties':[True]}),
dict(route='geometry.triangle_metrics',args={'sides':[1,2,4]}),
]
for row in invalid:assert exe.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p04c-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
