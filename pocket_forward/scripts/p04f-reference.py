import json,sys,math,pathlib
import numpy as np
from scipy.linalg import solve_sylvester,cholesky
from scipy.signal import freqz
from scipy.interpolate import KroghInterpolator
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90606);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for n in range(2,14):
 a=rng.normal(size=(n,n));m=a@a.T+np.eye(n);L=cholesky(m,lower=True);d=np.diag(L)
 add('linear.ldlt_factor',{'matrix':m.tolist()},{'lower':(L/d).tolist(),'diagonal':(d*d).tolist()})
 p,q=rng.normal(size=(1+n%4,1+n%4)),rng.normal(size=(1+n%3,1+n%3));p=p@p.T+np.eye(len(p));q=q@q.T+np.eye(len(q));c=rng.normal(size=(len(p),len(q)));x=solve_sylvester(p,q,c)
 add('linear.sylvester_solve',{'left':p.tolist(),'right':q.tolist(),'target':c.tolist()},{'solution':x.tolist(),'residual_l2':0})
 v=rng.normal(size=n);z=rng.normal(size=n);H=np.eye(n)-2*np.outer(z,z)/(z@z)
 add('linear.householder_reflect',{'normal':z.tolist(),'vector':v.tolist()},{'vector':(H@v).tolist()})
 p=rng.uniform(-1,1,n//2+1);q=rng.uniform(-1,1,3);u=np.polynomial.Polynomial(p)(np.polynomial.Polynomial(q))
 add('numerics.polynomial_compose',{'outer':p.tolist(),'inner':q.tolist()},{'coefficients':u.coef.tolist()})
 # Construct known Newton polynomial via independent polynomial algebra.
 x=np.linspace(-1,1,n);d=rng.uniform(-1,1,n);poly=np.polynomial.Polynomial([d[0]]);basis=np.polynomial.Polynomial([1])
 for k in range(1,n):basis*=np.polynomial.Polynomial([-x[k-1],1]);poly+=d[k]*basis
 y=poly(x);z=np.linspace(-1,1,5)
 # Recover coefficients through independent dense Vandermonde-like Newton basis solve.
 B=np.column_stack([np.prod(x[:,None]-x[None,:k],axis=1) for k in range(n)])
 dc=np.linalg.solve(B,y)
 add('numerics.newton_divided_differences',{'knots':x.tolist(),'values':y.tolist(),'points':z.tolist()},{'coefficients':dc.tolist(),'values':KroghInterpolator(x,y)(z).tolist()})
 c=rng.normal(size=2*n);w=np.linspace(0,np.pi,n);_,h=freqz(c,worN=w)
 add('signal.fir_frequency_response',{'coefficients':c.tolist(),'radians':w.tolist()},{'real':h.real.tolist(),'imaginary':h.imag.tolist(),'magnitude':abs(h).tolist()})
 center=rng.normal(size=2);radius=float(rng.uniform(1,5));ang=np.array([.25,2.3,4.3])+rng.uniform(-.2,.2,3);pts=center+radius*np.stack([np.cos(ang),np.sin(ang)],axis=1)
 add('geometry.circle_from_points',{'points':pts.tolist()},{'center':center.tolist(),'radius':radius})
 point=rng.normal(size=2);u=rng.normal(size=2);v=np.array([-u[1],u[0]]);p=np.stack([point-u,point+u]);q=np.stack([point-v,point+2*v])
 add('geometry.segment_intersection',{'first':p.tolist(),'second':q.tolist()},{'intersects':True,'point':point.tolist()})
 p0,o,n0=rng.normal(size=(3,3));n0/=np.linalg.norm(n0);d=float(n0@(p0-o));P=np.eye(3)-np.outer(n0,n0)
 add('geometry.project_plane',{'normal':n0.tolist(),'origin':o.tolist(),'point':p0.tolist()},{'point':(P@(p0-o)+o).tolist(),'signed_distance':d})
 a=rng.normal(size=(n,n));c=a.diagonal();r=np.sum(abs(a-np.diag(c)),axis=1);lo=float(min(c-r));hi=float(max(c+r))
 assert all(lo-1e-9<=z.real<=hi+1e-9 and np.any(abs(z-c)<=r+1e-9) for z in np.linalg.eigvals(a))
 add('linear.gershgorin_disks',{'matrix':a.tolist()},{'centers':c.tolist(),'radii':r.tolist(),'real_lower':lo,'real_upper':hi})
add('geometry.segment_intersection',{'first':[[0,0],[1,1]],'second':[[1,1],[2,0]]},{'intersects':True,'point':[1,1]})
add('geometry.segment_intersection',{'first':[[0,0],[1,1]],'second':[[2,1],[2,3]]},{'intersects':False,'point':None})
add('geometry.segment_intersection',{'first':[[0,0],[1,0]],'second':[[0,1],[1,1]]},{'intersects':False,'point':None})
add('linear.ldlt_factor',{'matrix':np.eye(24).tolist()},{'lower':np.eye(24).tolist(),'diagonal':[1]*24})
add('signal.fir_frequency_response',{'coefficients':[1]+[0]*255,'radians':np.linspace(0,np.pi,256).tolist()},{'real':[1]*256,'imaginary':[0]*256,'magnitude':[1]*256})
add('numerics.polynomial_compose',{'outer':[0]*8+[1],'inner':[0]*8+[1]},{'coefficients':[0]*64+[1]})
add('linear.householder_reflect',{'normal':[1]+[0]*255,'vector':[1]*256},{'vector':[-1]+[1]*255})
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
dict(route='linear.ldlt_factor',args={'matrix':[[1,0],[1,1]]}),
dict(route='linear.sylvester_solve',args={'left':np.eye(5).tolist(),'right':[[1]],'target':[[1]]*5}),
dict(route='linear.householder_reflect',args={'normal':[True],'vector':[1]}),
dict(route='numerics.newton_divided_differences',args={'knots':[1,1+1e-14],'values':[1,2],'points':[1]}),
dict(route='signal.fir_frequency_response',args={'coefficients':[1]*257,'radians':[0]}),
dict(route='geometry.segment_intersection',args={'first':[[0,0],[1,0]],'second':[[0,1],[1,1+1e-14]]}),
dict(route='geometry.project_plane',args={'normal':[1,2],'point':[1,2,3],'origin':[0,0,0]}),
dict(route='linear.gershgorin_disks',args={'matrix':[[1,True],[0,1]]}),
]
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04f-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
