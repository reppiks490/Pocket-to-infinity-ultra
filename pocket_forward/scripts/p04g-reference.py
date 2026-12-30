import json,sys,math,pathlib
import numpy as np
from scipy.linalg import cholesky
from scipy.interpolate import CubicSpline,pade
from scipy.signal import savgol_filter,welch
from scipy.spatial.transform import Rotation
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90707);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for n in range(2,13):
 m=rng.normal(size=(n,n));np.fill_diagonal(m,0);m+=np.diag(np.sum(abs(m),axis=1)*2+1);b=rng.normal(size=n);v=rng.normal(size=n);x=v.copy();k=1+n;tol=1e-12;D=np.diag(m);R=m-np.diag(D);count=0;scale=max(1,np.linalg.norm(b));res=np.linalg.norm(m@x-b)
 while count<k and res>tol*scale:x=(b-R@x)/D;count+=1;res=np.linalg.norm(m@x-b)
 add('linear.jacobi_solve',{'matrix':m.tolist(),'rhs':b.tolist(),'initial':v.tolist(),'iterations':k,'tolerance':tol},{'solution':x.tolist(),'iterations':count,'converged':bool(res<=tol*scale),'residual_l2':float(res)})
 A=rng.normal(size=(n,n));A=A@A.T+np.eye(n);B=rng.normal(size=(n,3));C=rng.normal(size=(3,3));add('linear.schur_complement',{'leading':A.tolist(),'cross':B.tolist(),'trailing':C.tolist()},{'matrix':(C-B.T@np.linalg.solve(A,B)).tolist()})
 L=cholesky(A,lower=True);u=rng.normal(size=n)*.05
 for direction,sign in [('update',1),('downdate',-1)]:add('linear.cholesky_rank1',{'lower':L.tolist(),'vector':u.tolist(),'direction':direction},{'lower':cholesky(A+sign*np.outer(u,u),lower=True).tolist()})
 m2=1+n%4;n2=1+n%3;c=[1/math.factorial(i) for i in range(m2+n2+1)];p,q=pade(c,n2,m2)
 add('numerics.pade_series',{'coefficients':c,'numerator_degree':m2,'denominator_degree':n2},{'numerator':p.c[::-1].tolist(),'denominator':q.c[::-1].tolist()})
 x=np.cumsum(rng.uniform(.1,1,n));y=rng.normal(size=n);cs=CubicSpline(x,y,bc_type='natural');pieces=[cs.integrate(x[i],x[i+1]) for i in range(n-1)]
 add('numerics.natural_spline_integral',{'knots':x.tolist(),'values':y.tolist()},{'integral':float(sum(pieces)),'interval_integrals':list(map(float,pieces))})
 x=rng.normal(size=2*n+9);w=3+2*(n%4);p=min(3,w-1);d=n%(p+1);h=.5;z=savgol_filter(x,w,p,deriv=d,delta=h)
 add('signal.savitzky_golay',{'values':x.tolist(),'window':w,'degree':p,'derivative':d,'spacing':h},{'values':z[w//2:len(x)-w//2].tolist(),'offset':w//2})
 seg=n+3;overlap=n%seg;fs=13.;f,P=welch(x,fs,window='hann',nperseg=seg,noverlap=overlap,detrend='constant',scaling='density')
 add('signal.welch_psd',{'values':x.tolist(),'sampling_rate':fs,'segment_length':seg,'overlap':overlap},{'frequency':f.tolist(),'psd':P.tolist(),'segments':1+(len(x)-seg)//(seg-overlap)})
 v=np.array([[0,0],[2,1],[1,3]],dtype=float)+rng.normal(size=2);w=rng.uniform(-1,1,3);w/=sum(w);p=w@v
 add('geometry.triangle_barycentric',{'vertices':v.tolist(),'point':p.tolist()},{'weights':w.tolist()})
 q=rng.normal(size=4);v=rng.normal(size=3);rot=Rotation.from_quat(q[[1,2,3,0]])
 add('geometry.quaternion_rotate',{'quaternion':q.tolist(),'vector':v.tolist()},{'vector':rot.apply(v).tolist()})
 d=2+n%2;p=rng.normal(size=d);q=p+rng.uniform(0,2,d);u=rng.normal(size=d);v=u+rng.uniform(0,2,d);lo=np.maximum(p,u);hi=np.minimum(q,v);inside=bool(np.all(lo<=hi))
 add('geometry.aabb_overlap',{'first_min':p.tolist(),'first_max':q.tolist(),'second_min':u.tolist(),'second_max':v.tolist()},{'intersects':inside,'intersection_min':lo.tolist() if inside else None,'intersection_max':hi.tolist() if inside else None,'measure':float(np.prod(hi-lo)) if inside else 0})
add('linear.jacobi_solve',{'matrix':np.eye(24).tolist(),'rhs':[2]*24,'initial':[0]*24,'iterations':256,'tolerance':1e-10},{'solution':[2]*24,'iterations':1,'converged':True,'residual_l2':0})
x=np.arange(65);add('numerics.natural_spline_integral',{'knots':x.tolist(),'values':x.tolist()},{'integral':2048,'interval_integrals':(x[:-1]+.5).tolist()})
add('signal.savitzky_golay',{'values':list(range(256)),'window':31,'degree':5,'derivative':1,'spacing':1},{'values':[1]*226,'offset':15})
add('signal.welch_psd',{'values':[2]*256,'sampling_rate':100,'segment_length':128,'overlap':127},{'frequency':(np.arange(65)*100/128).tolist(),'psd':[0]*65,'segments':129})
add('geometry.aabb_overlap',{'first_min':[0,0,0],'first_max':[1,1,1],'second_min':[1,0,0],'second_max':[2,1,1]},{'intersects':True,'intersection_min':[1,0,0],'intersection_max':[1,1,1],'measure':0})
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
dict(route='linear.jacobi_solve',args={'matrix':[[1]],'rhs':[1],'initial':[0],'iterations':257,'tolerance':.1}),
dict(route='linear.schur_complement',args={'leading':np.eye(13).tolist(),'cross':[[1]]*13,'trailing':[[1]]}),
dict(route='linear.cholesky_rank1',args={'lower':[[1,1],[0,1]],'vector':[1,1],'direction':'update'}),
dict(route='numerics.pade_series',args={'coefficients':[1],'numerator_degree':9,'denominator_degree':0}),
dict(route='numerics.natural_spline_integral',args={'knots':[1,1+1e-14],'values':[1,2]}),
dict(route='signal.savitzky_golay',args={'values':[1]*31,'window':31,'degree':6,'derivative':0,'spacing':1}),
dict(route='signal.welch_psd',args={'values':[1]*128,'sampling_rate':1,'segment_length':128,'overlap':128}),
dict(route='geometry.quaternion_rotate',args={'quaternion':[True,0,0,0],'vector':[1,2,3]}),
dict(route='geometry.aabb_overlap',args={'first_min':[0,0],'first_max':[1,1,1],'second_min':[0,0],'second_max':[1,1]})
]
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04g-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
