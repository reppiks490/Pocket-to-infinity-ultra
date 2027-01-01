import json,pathlib,math,statistics
from scipy import special,stats
from pocket_executor import Executor
e=Executor();assert len(e.routes)==1000
cases=[];bad=[]
def check(name,a,v=None,status='EXECUTED'):
 r='sheet.'+name.lower().replace('.','_');q=e.run(r,{'args':a},'execute')
 if q['status']!=status:
  bad.append((r,a,v,q.get('result'),q['status']));return
 if status=='EXECUTED':
  actual=q['result']['value']
  if isinstance(v,list):ok=actual==v
  else:ok=math.isclose(actual,v,rel_tol=3e-6,abs_tol=2e-9)
  if not ok:bad.append((r,a,v,actual,q['status']));return
 cases.append({'route':r,'arguments':{'args':a},'status':status,'attempted':q['attempted'],'result':q.get('result')})
for n,fn in [('BESSELI',special.iv),('BESSELJ',special.jv),('BESSELK',special.kv),('BESSELY',special.yv)]:
 for x in [.5,1.5,4,8,12]:
  for order in [0,1,3,8]:check(n,[x,order],float(fn(order,x)))
for x in [-3,-.5,0,.745,2,8]:check('ERF',[x],math.erf(x))
for x in [-.9,-.1,0,.75,.95]:check('FISHER',[x],math.atanh(x))
for x in [-3,-.25,0,.9729550745276566,8]:check('FISHERINV',[x],math.tanh(x))
for values in [[.001,1000],[1,2,8],[4,5,8,7,11,4,3],[.1]*32,[1000]*32]:
 check('GEOMEAN',[values],statistics.geometric_mean(values));check('HARMEAN',[values],statistics.harmonic_mean(values))
for v in [[1,1,2,2,3],[2,1,2,1],[3,3,1],[0,0,-1,-1]]:check('MODE.MULT',[v],statistics.multimode(v))
for a in [([1,2,3,4],[.1,.3,.2,.4],2,3),([-2,0,5],[.25,.5,.25],-1,10),([1,2],[.4,.6],3,4),([1,2],[.4,.6],1,1)]:
 x,p,lo,hi=a;check('PROB',list(a),sum(v for k,v in zip(x,p) if lo<=k<=hi))
neg={'BESSELI':[0,1],'BESSELJ':[1.5,1.5],'BESSELK':[1,9999],'BESSELY':[-1,1],'ERF':[9],'FISHER':[1],'FISHERINV':[9],'GEOMEAN':[[0,1]],'HARMEAN':[[1,-1]],'MODE.MULT':[[1,'x']],'PROB':[[1,2],[.2,.2],1,2]}
for n,a in neg.items():
 for b in [a,[],[{}]]:check(n,b,status='REFUSED')
pathlib.Path('F_SPECIAL_W62_PY.json').write_text(json.dumps(cases,indent=2));print('cases',len(cases),'mismatches',len(bad));print(*bad,sep='\n');assert not bad
