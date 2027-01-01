"""Independent decimal presentation audit for abstract rational layout labels."""
import sys,pathlib,json,random
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from collections import defaultdict
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from display import evaluate
rng=random.Random(1008);fields=points=refusals=collisions=0
def fmt(x,n,mode):
 with localcontext() as ctx:
  ctx.prec=180
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP)
  if not d:d=abs(d)
  return format(d,"f")
for j in range(72):
 n=[0,1,2,4,8,32][j%6];mode=['half_even','half_up'][(j//6)%2]
 a,b,c,d,t,u=[F(rng.randrange(-20,21),rng.randrange(1,23)) for _ in range(6)] if j%3 else [F(x) for x in [1,0,0,1,0,0]]
 p=[(F(rng.randrange(-100,101),10**n*2),F(rng.randrange(-100,101),10**n*2)) for _ in range(60)]
 p += [(F(1,1000),F(0)),(F(2,1000),F(0)),p[0],p[0]]
 q=dict(matrix=[[str(a),str(b),str(t)],[str(c),str(d),str(u)]],points=[list(map(str,x)) for x in p],places=n,mode=mode)
 r=evaluate(q);pr=r["presentation"];expected=[(a*x+b*y+t,c*x+d*y+u) for x,y in p];groups=defaultdict(list)
 for i,(row,(x,y)) in enumerate(zip(pr["rows"],expected)):
  label=(fmt(x,n,mode),fmt(y,n,mode));groups[label].append(i)
  assert row["display"]==list(label) and list(map(F,row["exact"]))==[x,y]
  assert list(map(F,row["display_minus_exact"]))==[F(label[0])-x,F(label[1])-y]
  fields+=6;points+=1
 want=[dict(display=list(k),indices=v) for k,v in groups.items() if len({expected[i] for i in v})>1]
 assert pr['display_collisions']==want and pr['distinct_exact_points']==len(set(expected)) and pr['distinct_display_points']==len(groups)
 fields+=3;collisions+=len(want)
good=dict(matrix=[['1','0','0'],['0','1','0']],points=[['0','1']],places=1,mode='half_even')
for bad in [dict(good,places=-1),dict(good,places=33),dict(good,places=True),dict(good,mode='floor'),dict(good,mode=False),dict(good,points=[]),dict(good,points=[['0','1']]*65),dict(good,extra=1)]:
 try:evaluate(bad)
 except ValueError:refusals+=1
 else:raise AssertionError('expected refusal')
print(json.dumps(dict(workloads=72,points=points,field_assertions=fields,collision_groups=collisions,refusals=refusals,scope='abstract decimal label presentation; pure evaluator only')))
