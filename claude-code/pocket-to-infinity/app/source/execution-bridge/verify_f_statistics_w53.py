import json,pathlib,math
from scipy import stats,special
from pocket_executor import Executor
e=Executor();cases=[];bad=[]
def test(name,a,v):
 route='sheet.'+name.lower().replace('.','_');r=e.run(route,{'args':a},'execute')
 if r['status']!='EXECUTED' or not math.isclose(r['result']['value'],v,rel_tol=2e-6,abs_tol=2e-9):
  bad.append((route,a,v,r.get('result'),r['status']))
 else: cases.append(dict(route=route,arguments={'args':a},expected=float(v),status='EXECUTED',result=r['result'],attempted=r['attempted']))
def dist(n,d,args,points):
 for x in points:
  for c in [False,True]:test(n,[x,*args,c],d.cdf(x) if c else d.pdf(x))
def inv(n,d,args):
 for p in [.1,.5,.9]:test(n,[p,*args],d.ppf(p))
dist('BETA.DIST',stats.beta(2,5),[2,5],[.2,.5,.8])
for p in [.1,.5,.9]:test('BETA.INV',[p,2,5,1,3],stats.beta(2,5,loc=1,scale=2).ppf(p))
for x in [0,3,10]:
 for c in [False,True]:test('BINOM.DIST',[x,10,.3,c],(stats.binom.cdf if c else stats.binom.pmf)(x,10,.3))
for a,b in [(1,1),(2,6),(0,10)]:test('BINOM.DIST.RANGE',[10,.3,a,b],stats.binom.cdf(b,10,.3)-stats.binom.cdf(a-1,10,.3))
for p in [.1,.5,.9]:test('BINOM.INV',[10,.3,p],stats.binom.ppf(p,10,.3))
dist('CHISQ.DIST',stats.chi2(5),[5],[.5,3,8]);inv('CHISQ.INV',stats.chi2(5),[5])
dist('EXPON.DIST',stats.expon(scale=.5),[2],[0,.4,1])
dist('F.DIST',stats.f(6,4),[6,4],[.2,1,4]);inv('F.INV',stats.f(6,4),[6,4])
for x in [.5,2.5,10]:test('GAMMA',[x],special.gamma(x));test('GAMMALN',[x],special.gammaln(x))
dist('GAMMA.DIST',stats.gamma(3,scale=2),[3,2],[.5,3,8]);inv('GAMMA.INV',stats.gamma(3,scale=2),[3,2])
for x in [0,2,4]:
 for c in [False,True]:test('HYPGEOM.DIST',[x,4,8,20,c],(stats.hypergeom.cdf if c else stats.hypergeom.pmf)(x,20,8,4))
dist('LOGNORM.DIST',stats.lognorm(.8,scale=math.exp(1)),[1,.8],[.5,2,5]);inv('LOGNORM.INV',stats.lognorm(.8,scale=math.exp(1)),[1,.8])
for x in [0,3,10]:
 for c in [False,True]:test('NEGBINOM.DIST',[x,5,.3,c],(stats.nbinom.cdf if c else stats.nbinom.pmf)(x,5,.3))
dist('NORM.DIST',stats.norm(2,3),[2,3],[-2,2,5]);inv('NORM.INV',stats.norm(2,3),[2,3])
for x in [0,2,5]:
 for c in [False,True]:test('POISSON.DIST',[x,3,c],(stats.poisson.cdf if c else stats.poisson.pmf)(x,3))
dist('T.DIST',stats.t(5),[5],[-2,0,2]);inv('T.INV',stats.t(5),[5])
dist('WEIBULL.DIST',stats.weibull_min(2,scale=3),[2,3],[.5,2,5])
invalid={'BETA.DIST':[2,2,5,True],'BETA.INV':[0,2,5,0,1],'BINOM.DIST':[11,10,.3,True],'BINOM.DIST.RANGE':[10,.3,6,2],'BINOM.INV':[10,1,.5],'CHISQ.DIST':[1,0,True],'CHISQ.INV':[0,5],'EXPON.DIST':[1,-1,True],'F.DIST':[1,0,5,True],'F.INV':[1,5,5],'GAMMA':[-1],'GAMMALN':[0],'GAMMA.DIST':[1,-1,2,True],'GAMMA.INV':[0,3,2],'HYPGEOM.DIST':[5,4,8,20,True],'LOGNORM.DIST':[0,1,.8,True],'LOGNORM.INV':[.5,1,0],'NEGBINOM.DIST':[3,0,.3,True],'NORM.DIST':[1,0,0,True],'NORM.INV':[1,0,1],'POISSON.DIST':[2.5,3,True],'T.DIST':[1,0,True],'T.INV':[0,5],'WEIBULL.DIST':[1,-1,3,True]}
for name,args in invalid.items():
 route='sheet.'+name.lower().replace('.','_')
 for a in [args,[],[{}]]:
  r=e.run(route,{'args':a},'execute')
  assert r['status']=='REFUSED',(route,a,r)
  cases.append(dict(route=route,arguments={'args':a},status='REFUSED',attempted=r['attempted']))
pathlib.Path('F_STATISTICS_W53_PY.json').write_text(json.dumps(cases,indent=2));print('cases',len(cases),'mismatches',len(bad));print(*bad,sep='\n')
assert not bad
