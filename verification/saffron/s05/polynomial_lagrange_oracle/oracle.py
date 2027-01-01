"""Independent Lagrange formula, exact known polynomial, Decimal display controls."""
import hashlib,json,random
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
PINS={'poly_interp.py':'db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf','poly_round.py':'6e95a102c22605d4aee54d88d2ac79af37e7b0a94ac626a5981deeccdc307c20','poly_coverage.py':'90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from poly_interp import interpolate
from poly_round import report
from poly_coverage import audit
def lagrange(nodes,x):
 s=F(0)
 for i,(a,b) in enumerate(nodes):
  v=b
  for j,(z,_) in enumerate(nodes):
   if j!=i:v*= (x-z)/(a-z)
  s+=v
 return s
def main():
 rng=random.Random(20270101);checks=0;collisions=0
 for case in range(120):
  n=2+case%11;off=10**18 if case%2 else -100;co=[rng.randint(-3,3) for _ in range(n)]
  def f(t):return sum(c*t**j for j,c in enumerate(co))
  nodes=[(F(off+i),F(f(i))) for i in range(n)];pts=[dict(x=str(x),y=str(y)) for x,y in nodes];rng.shuffle(pts)
  qs=[F(off+i,1)+F(1,2) for i in range(n-1)]+[F(off),F(off+n-1),F(off-1),F(off+n)]
  data=dict(points=pts,queries=list(map(str,qs)));r=interpolate(data)
  assert r==interpolate(dict(points=pts[::-1],queries=data['queries']))
  collisions+=r['float_x_collision']
  for x,q in zip(qs,r['queries']):
   if nodes[0][0]<=x<=nodes[-1][0]:assert F(q['y'])==lagrange(nodes,x)==f(x-off);checks+=1
   else:assert q['y'] is None
  assert r['degree']==max([0]+[i for i,c in enumerate(co) if c])
 rounded=0
 for i in range(-30,31):
  x=F(i,8);d=dict(points=[dict(x='-4',y='-4'),dict(x='4',y='4')],queries=[str(x)])
  for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
   with localcontext() as ctx:
    ctx.prec=80;expected=(D(x.numerator)/D(x.denominator)).quantize(D('.01'),rounding=rounding)
   q=report(dict(data=d,digits=2,mode=mode,tolerance='1/100'))['queries'][0]
   assert D(q['display'])==expected and F(q['residual'])==F(expected)-x;rounded+=1
 for mask in range(64):
  p=[dict(x=str(i),**({'y':str(i*i)} if mask>>i&1 else {})) for i in range(6)]
  a=audit(dict(points=p,queries=['0','5','5/2']));ns=[(F(i),F(i*i)) for i in range(6) if mask>>i&1];assert a['coverage']['complete']==len(ns)
  assert (a['full'] is not None)==(mask==63)
  if len(ns)>=2:
   for q in a['known']['queries']:
    x=F(q['x'])
    if ns[0][0]<=x<=ns[-1][0]:assert F(q['y'])==lagrange(ns,x)
    else:assert q['y'] is None
  else:assert a['known'] is None
 assert lagrange([(F(0),F(0)),(F(1),F(1)),(F(2),F(4))],F(1,2))!=F(1,2)
 print(json.dumps(dict(cases=120,exact_queries=checks,float_collisions=collisions,rounding_controls=rounded,sparse_masks=64,mismatches=0,wrong_linear_disconfirmed=True,scope='actual isolated Python, abstract polynomial only'),sort_keys=True,indent=2))
if __name__=='__main__':main()
