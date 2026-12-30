import json,sys,math,pathlib
import numpy as np
from scipy.special import roots_legendre
from scipy.signal import lfilter,group_delay
from scipy.spatial.transform import Rotation,Slerp
from scipy.spatial import ConvexHull
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90808);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for n in range(3,15):
 A=rng.normal(size=(n,2));v=rng.normal(size=n);p=A@np.linalg.lstsq(A,v,rcond=None)[0];res=v-p
 add('linear.orthogonal_project',{'basis':A.tolist(),'vector':v.tolist()},{'projection':p.tolist(),'residual':res.tolist(),'residual_l2':float(np.linalg.norm(res))})
 l=rng.uniform(-.5,.5,n-1);u=rng.uniform(-.5,.5,n-1);d=np.arange(2,n+2,dtype=float);b=rng.normal(size=n);cu,cl=rng.uniform(-.5,.5,2);M=np.diag(d)+np.diag(l,-1)+np.diag(u,1);M[0,-1]=cu;M[-1,0]=cl
 add('linear.cyclic_tridiagonal_solve',{'lower':l.tolist(),'diagonal':d.tolist(),'upper':u.tolist(),'corner_upper':float(cu),'corner_lower':float(cl),'rhs':b.tolist()},{'solution':np.linalg.solve(M,b).tolist(),'residual_l2':0})
 c=rng.normal(size=n);x=np.linspace(-1,1,n*2)
 add('numerics.legendre_series',{'coefficients':c.tolist(),'points':x.tolist()},{'values':np.polynomial.legendre.legval(x,c).tolist()})
 m=rng.normal(size=(n%5+1,n%5+1));m=-m@m.T-np.eye(len(m));x=rng.normal(size=len(m));b=rng.normal(size=len(m));h=.4;M=np.eye(len(m))-h*m;states=[x.copy()]
 for _ in range(7):x=np.linalg.solve(M,x+h*b);states.append(x.copy())
 add('numerics.ode_backward_euler_linear',{'matrix':m.tolist(),'offset':b.tolist(),'initial':states[0].tolist(),'step':h,'steps':7},{'states':np.array(states).tolist(),'final':x.tolist()})
 phase=np.cumsum(rng.uniform(-2,2,n*3));phase=(phase+np.pi)%(2*np.pi)-np.pi
 add('signal.phase_unwrap',{'radians':phase.tolist()},{'radians':np.unwrap(phase).tolist()})
 v=rng.normal(size=n*3);c=rng.normal(size=n);factor=n%4+1
 add('signal.fir_decimate',{'values':v.tolist(),'coefficients':c.tolist(),'factor':factor},{'values':lfilter(c,[1],v)[::factor].tolist(),'indices':list(range(0,len(v),factor))})
 c=np.r_[10,rng.uniform(-.2,.2,n)];p=np.linspace(0,np.pi,n);_,g=group_delay((c,[1]),w=p)
 add('signal.fir_group_delay',{'coefficients':c.tolist(),'radians':p.tolist()},{'samples':g.tolist()})
 a,b=rng.normal(size=(2,4));a/=np.linalg.norm(a);b/=np.linalg.norm(b);fractions=np.linspace(0,1,n);rot=Rotation.from_quat(np.array([a,b])[:,[1,2,3,0]]);q=Slerp([0,1],rot)(fractions).as_quat()[:,[3,0,1,2]]
 q=np.array([z if z@a>=0 else -z for z in q])
 add('geometry.quaternion_slerp',{'first':a.tolist(),'second':b.tolist(),'fractions':fractions.tolist()},{'quaternions':q.tolist()})
 p=rng.normal(size=(4,3));hull=ConvexHull(p);areas=[np.linalg.norm(np.cross(p[j]-p[i],p[k]-p[i]))/2 for i,j,k in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)]]
 add('geometry.tetrahedron_metrics',{'vertices':p.tolist()},{'volume':float(hull.volume),'face_areas':list(map(float,areas)),'surface_area':float(hull.area),'centroid':p.mean(axis=0).tolist()})
for n in range(1,33):
 x,w=roots_legendre(n)
 assert abs(sum(w)-2)<1e-12
 for j in range(2*n):assert abs(np.dot(w,x**j)-(0 if j%2 else 2/(j+1)))<1e-11
 add('numerics.gauss_legendre_rule',{'order':n},{'nodes':x.tolist(),'weights':w.tolist()})
add('signal.phase_unwrap',{'radians':[0,math.pi,0,-math.pi,0]},{'radians':[0,math.pi,0,-math.pi,0]})
add('geometry.quaternion_slerp',{'first':[1,0,0,0],'second':[-1,0,0,0],'fractions':[0,.5,1]},{'quaternions':[[1,0,0,0]]*3})
add('linear.orthogonal_project',{'basis':np.eye(64,24).tolist(),'vector':[1]*64},{'projection':[1]*24+[0]*40,'residual':[0]*24+[1]*40,'residual_l2':math.sqrt(40)})
add('numerics.ode_backward_euler_linear',{'matrix':[[0]],'offset':[1],'initial':[0],'step':.25,'steps':128},{'states':[[i*.25] for i in range(129)],'final':[32]})
add('signal.fir_group_delay',{'coefficients':[0]*127+[1],'radians':np.linspace(0,np.pi,256).tolist()},{'samples':[127]*256})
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
dict(route='linear.orthogonal_project',args={'basis':[[1,1],[2,2]],'vector':[1,1]}),
dict(route='linear.cyclic_tridiagonal_solve',args={'lower':[1],'diagonal':[1,1,1],'upper':[1,1],'corner_upper':1,'corner_lower':1,'rhs':[1,1,1]}),
dict(route='numerics.gauss_legendre_rule',args={'order':True}),
dict(route='numerics.ode_backward_euler_linear',args={'matrix':[[0]],'offset':[1],'initial':[0],'step':.25,'steps':129}),
dict(route='signal.fir_decimate',args={'values':[1],'coefficients':[1]*129,'factor':1}),
dict(route='signal.fir_group_delay',args={'coefficients':[1,1],'radians':[math.pi]}),
dict(route='geometry.quaternion_slerp',args={'first':[1,0,0,0],'second':[1,0,0,0],'fractions':[1.1]}),
dict(route='geometry.tetrahedron_metrics',args={'vertices':[[0,0],[1,0],[0,1],[1,1]]})
]
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04h-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
