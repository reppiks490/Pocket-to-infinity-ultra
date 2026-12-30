import pathlib,sys,json,math,random,itertools
import numpy as np
from scipy.stats import rankdata,spearmanr
from scipy.linalg import toeplitz,solve
# Independent randomization covariance projection, not the scalar Q formula.
def cochran_matrix(m):
 n,k=m.shape;p=m.mean(axis=1);cov=np.zeros((k,k))
 for prob in p:
  v=prob*(1-prob);cov+=np.eye(k)*v+(np.ones((k,k))-np.eye(k))*(-v/(k-1))
 score=m.sum(axis=0)-m.sum()/k
 return float(score@np.linalg.pinv(cov)@score)
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
rng=random.Random(1207);rows=[];invalid=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-10),(x,y)
 else:assert x==y,(x,y)
for n in range(3,9):
 for trial in range(4):
  x=np.array([rng.randrange(0,4) for _ in range(n)])
  if np.ptp(x)>0:
   idx=np.triu_indices(n,1);perms=np.array(list(itertools.permutations(x)));DIST=np.sign(perms[:,idx[1]]-perms[:,idx[0]]).sum(axis=1);score=int(np.sign(x[idx[1]]-x[idx[0]]).sum());variance=float(np.var(DIST))
   add('stats.mann_kendall',{'values':x.tolist()},{'score':score,'variance':variance,'z_continuity_corrected':(score-np.sign(score))/math.sqrt(variance),'count':n})
  y=np.array([rng.randrange(0,4) for _ in range(n)])
  if np.ptp(x)>0 and np.ptp(y)>0:
   rho=float(spearmanr(x,y).statistic);rx=rankdata(x);ry=rankdata(y);rx-=rx.mean();ry-=ry.mean();perms=np.array(list(itertools.permutations(ry)));dot=float(rx@ry);extreme=int(np.sum(np.abs(perms@rx)>=abs(dot)-1e-10));total=math.factorial(n)
   add('stats.spearman_permutation_exact',{'x':x.tolist(),'y':y.tolist()},{'rho':rho,'p_value':extreme/total,'permutations':total,'extreme':extreme,'count':n})
for n in range(3,35):
 k=3+n%5;m=np.array([[rng.randrange(2) for _ in range(k)] for _ in range(n)])
 if np.any((m.sum(axis=1)>0)&(m.sum(axis=1)<k)):
  q=cochran_matrix(m)
  add('stats.cochran_q',{'blocks':m.tolist()},{'statistic':q,'df':k-1,'blocks':n,'column_successes':m.sum(axis=0).tolist()})
 x=np.array([rng.uniform(-3,5) for _ in range(n)]);lag=min(6,n-2);z=x-x.mean();cov=np.correlate(z,z,'full')[n-1:n+lag]/n;pac=[]
 for j in range(1,lag+1):
  b=solve(toeplitz(cov[:j]),cov[1:j+1],assume_a='pos');pac.append(float(b[-1]))
 innovation=float(cov[0]-cov[1:lag+1]@b)
 add('forecast.partial_autocorrelation',{'values':x.tolist(),'max_lag':lag},{'pacf':pac,'innovation_variance':innovation,'lag':lag,'count':n})
# max bounds and all labelled permutation exact extreme
n=256;s=n*(n-1)//2;v=n*(n-1)*(2*n+5)/18
add('stats.mann_kendall',{'values':list(range(n))},{'score':s,'variance':v,'z_continuity_corrected':(s-1)/math.sqrt(v),'count':n})
add('stats.spearman_permutation_exact',{'x':list(range(8)),'y':list(range(8))},{'rho':1,'p_value':2/math.factorial(8),'permutations':math.factorial(8),'extreme':2,'count':8})
m=np.array([[0,1,0,1]*6]*64+[[1,0,1,0]*6]*64);q=cochran_matrix(m)
add('stats.cochran_q',{'blocks':m.tolist()},{'statistic':q,'df':23,'blocks':128,'column_successes':m.sum(axis=0).tolist()})
x=np.array([rng.uniform(-5,5) for _ in range(256)]);z=x-x.mean();c=np.correlate(z,z,'full')[255:288]/256;pac=[float(solve(toeplitz(c[:j]),c[1:j+1],assume_a='pos')[-1]) for j in range(1,33)];b=solve(toeplitz(c[:32]),c[1:33],assume_a='pos')
add('forecast.partial_autocorrelation',{'values':x.tolist(),'max_lag':32},{'pacf':pac,'innovation_variance':float(c[0]-c[1:33]@b),'lag':32,'count':256})
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-4:]
for c in cases:add(c['route'],c['args'],c['expected']);invalid.append(dict(route=c['route'],args=c['invalid']))
for route,args in [('stats.mann_kendall',{'values':[True,1,2]}),('stats.spearman_permutation_exact',{'x':list(range(9)),'y':list(range(9))}),('stats.cochran_q',{'blocks':[[0,1,2],[0,1,0]]}),('stats.cochran_q',{'blocks':[[0,1,0],[1,0]]}),('forecast.partial_autocorrelation',{'values':[1,2,3],'max_lag':2}),('forecast.partial_autocorrelation',{'values':list(range(256)),'max_lag':33})]:invalid.append(dict(route=route,args=args))
e=Executor(lambda *a: (_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
for row in invalid:assert e.run(row['route'],row['args'],'execute')['status']=='REFUSED',row
(root/'p12g-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
print(len(rows),'independent Python positives;',len(invalid),'negative PASS')
