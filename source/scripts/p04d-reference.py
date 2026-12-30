import json,sys,math,pathlib,itertools
from decimal import Decimal,getcontext
import numpy as np
from scipy.linalg import expm
from scipy.fft import dct,idct
from scipy.integrate import romb
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=np.random.default_rng(90404);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for n in range(1,13):
 m=rng.uniform(-1,1,(n,n));k=n%7
 add('linear.matrix_power',{'matrix':m.tolist(),'exponent':k},{'matrix':np.linalg.matrix_power(m,k).tolist()})
 add('linear.matrix_exponential',{'matrix':m.tolist()},{'matrix':expm(m).tolist()})
 m=rng.normal(size=(n+4,n))
 add('linear.singular_values',{'matrix':m.tolist()},{'singular_values':np.linalg.svd(m,compute_uv=False).tolist()})
 y=rng.normal(size=n);z=dct(y,norm='ortho')
 add('signal.dct2',{'values':y.tolist()},{'coefficients':z.tolist()})
 add('signal.idct2',{'coefficients':z.tolist()},{'values':idct(z,norm='ortho').tolist()})
 x=np.cos(np.pi*(np.arange(n)+.5)/n);c=np.linspace(.1,1,n);v=np.polynomial.chebyshev.chebval(x,c);p=np.linspace(-1,1,n+2)
 add('numerics.chebyshev_approximation',{'values':v.tolist(),'points':p.tolist()},{'coefficients':c.tolist(),'values':np.polynomial.chebyshev.chebval(p,c).tolist()})
 n1=min(n,8);l=rng.uniform(-3,0,n1);u=rng.uniform(0,3,n1);c=rng.uniform(-2,2,n1);off=.75
 y=[float(off+np.dot(c,v)) for v in itertools.product(*zip(l,u))]
 add('uncertainty.affine_interval',{'coefficients':c.tolist(),'lower':l.tolist(),'upper':u.tolist(),'offset':off},{'lower':min(y),'upper':max(y)})
 x=rng.integers(1,1000,n).tolist();getcontext().prec=40
 add('physics.parallel_resistance',{'resistances_ohm':x},{'equivalent_ohm':float(Decimal(1)/sum(Decimal(1)/Decimal(v) for v in x))})
 for s in [1,2]:
  # Axis-aligned rectangles: independent geometric predicate.
  a,b=map(float,rng.uniform(1,10,2));p=[[0,0],[a/2,b/2],[a+1,b/2],[a,b/2],[-1,-1]]
  add('geometry.point_in_polygon',{'vertices':[[0,0],[a,0],[a,b],[0,b]],'points':p},{'classification':['boundary','inside','outside','boundary','outside']})
for k in range(1,8):
 n=2**k;h=1/n;x=np.linspace(0,1,n+1);y=np.exp(x);table=[]
 # Build lower triangle by independent trapezoid estimates at each coarser scale.
 for j in range(k+1):
  stride=2**(k-j);r=[float(np.trapezoid(y[::stride],dx=stride*h))]
  for i in range(1,j+1):r.append((4**i*r[-1]-table[-1][i-1])/(4**i-1))
  table.append(r)
 add('numerics.romberg_samples',{'values':y.tolist(),'spacing':h},{'integral':float(romb(y,dx=h)),'table':table})
# maximum shape and rank/zero controls
m=np.diag(np.arange(1,25,dtype=float));add('linear.singular_values',{'matrix':m.tolist()},{'singular_values':list(range(24,0,-1))})
add('linear.singular_values',{'matrix':[[1,1],[1,1],[0,0]]},{'singular_values':[2,0]})
add('linear.singular_values',{'matrix':[[0,0],[0,0]]},{'singular_values':[0,0]})
add('linear.matrix_exponential',{'matrix':[[0,128],[0,0]]},{'matrix':[[1,128],[0,1]]})
y=rng.normal(size=256);add('signal.dct2',{'values':y.tolist()},{'coefficients':dct(y,norm='ortho').tolist()})
add('geometry.point_in_polygon',{'vertices':[[0,0],[4,0],[4,4],[2,2],[0,4]],'points':[[2,1],[2,3],[2,2]]},{'classification':['inside','outside','boundary']})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(float,int)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y,(x,y)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-10:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]+[
dict(route='linear.matrix_power',args={'matrix':[[1]],'exponent':1.5}),
dict(route='linear.matrix_exponential',args={'matrix':np.eye(13).tolist()}),
dict(route='numerics.romberg_samples',args={'values':[1,2,3],'spacing':0}),
dict(route='numerics.chebyshev_approximation',args={'values':[1]*65,'points':[0]}),
dict(route='signal.dct2',args={'values':[1]*257}),
dict(route='geometry.point_in_polygon',args={'vertices':[[0,0],[2,0],[0,2]],'points':[[1,2,3]]}),
dict(route='uncertainty.affine_interval',args={'coefficients':[1],'lower':[0,1],'upper':[1,2],'offset':0}),
dict(route='physics.parallel_resistance',args={'resistances_ohm':[False]}),
]
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p04d-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
