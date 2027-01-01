"""Independent exact piecewise-linear equality membership checks."""
import bisect,json,random
from fractions import Fraction as F
from level_set import evaluate
rng=random.Random(1114);calls=checks=refused=0
for k in range(240):
 n=1+k%64
 xs=[F(10**20 if k%5==0 else -20)]
 for i in range(n-1):xs.append(xs[-1]+F(rng.randint(1,9),rng.randint(1,9)))
 ys=[F(rng.randint(-2,2),rng.randint(1,5)) for _ in xs]
 # use modest denominators in x to honor literal size on high-offset cases
 if k%5==0:xs=[F(10**20)+i for i in range(n)]
 t=F(0) if k%2 else F(1,3)
 args=dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],target=str(t))
 if any(len(r['x'])>24 for r in args['points']):continue
 out=evaluate(args);calls+=1
 comp=[(F(r['lower']),F(r['upper'])) for r in out['components']]
 assert len(comp)==out['component_count'] and all(a<=b for a,b in comp) and all(b<c for (_,b),(c,_) in zip(comp,comp[1:]))
 assert F(out['total_interval_width'])==sum((b-a for a,b in comp),F(0))
 def reference(x):
  i=bisect.bisect_left(xs,x)
  if i<n and xs[i]==x:return ys[i]==t
  if not 0<i<n:return False
  u,v=xs[i-1],xs[i];a,b=ys[i-1],ys[i]
  return a*(v-x)+b*(x-u)==t*(v-u)
 # independently generate edge candidates by solving the affine function in slope/intercept form.
 probes=set(xs+[xs[0]-1,xs[-1]+1])
 for i in range(n-1):
  a,b=xs[i:i+2];ya,yb=ys[i:i+2]
  probes.update(a+(b-a)*F(j,5) for j in range(1,5))
  if ya!=yb:
   slope=(yb-ya)/(b-a);intercept=ya-slope*a;root=(t-intercept)/slope
   if a<=root<=b:probes.add(root)
 for a,b in comp:probes.update([a,b,(a+b)/2])
 for x in probes:
  assert reference(x)==any(a<=x<=b for a,b in comp);checks+=1
 for edge,i in zip(out['edges'],range(n-1)):
  ya,yb=ys[i:i+2];want='plateau' if ya==yb==t else 'point' if ya!=yb and min(ya,yb)<=t<=max(ya,yb) else 'no_match'
  assert edge['status']==want;checks+=1
for bad in [dict(points=[],target="0"),dict(points=[dict(x="0",y="0")]*2,target="0"),dict(points=[dict(x="2",y="1"),dict(x="1",y="1")],target="1"),dict(points=[dict(x="1",y=None)],target="0"),dict(points=[dict(x="0",y="1/0")],target="0"),dict(points=[dict(x="0",y="0")],target="x"),dict(points=[dict(x=str(i),y="0") for i in range(65)],target="0")]:
 try:evaluate(bad)
 except ValueError:refused+=1
 else:raise AssertionError(bad)
print(json.dumps(dict(positive=calls,membership_and_edge_checks=checks,refusals=refused,scope="synthetic abstract scalar piecewise-linear equality only")))
