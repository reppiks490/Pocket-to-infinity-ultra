"""Independent homogeneous-coordinate and decimal controls for abstract layout math."""
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
import json,random,hashlib
from pathlib import Path
from affine import evaluate
from display import round_value
from sparse_affine import evaluate as sparse
def mult(m,v):
 return tuple(sum((x*y for x,y in zip(r,v)),F(0)) for r in m)
def inv3(m):
 a=[list(row)+[F(i==j) for j in range(3)] for i,row in enumerate(m)]
 for c in range(3):
  pivot=next((i for i in range(c,3) if a[i][c]),None)
  if pivot is None:return None
  a[c],a[pivot]=a[pivot],a[c]
  k=a[c][c];a[c]=[v/k for v in a[c]]
  for i in range(3):
   if i!=c:
    k=a[i][c];a[i]=[x-k*y for x,y in zip(a[i],a[c])]
 return [r[3:] for r in a]
def run():
 rng=random.Random(62);cases=120;pts=0;invertible=0;singular=0;lost=0
 for i in range(cases):
  if i<60:
   m=[[F(1),F(-1),F(0)],[F(0),F(1),F(0)]];p=[[F(10**26+j),F(10**26)] for j in range(1,9)]
  else:
   m=[[F(rng.randint(-12,12),rng.randint(1,7)) for j in range(3)] for k in range(2)]
   if i%3==0:m[1][0]=m[0][0]*2;m[1][1]=m[0][1]*2
   p=[[F(rng.randint(-50,50),rng.randint(1,9)) for j in range(2)] for k in range(8)]
  h=m+[[F(0),F(0),F(1)]];ref=[mult(h,x+[F(1)])[:2] for x in p]
  r=evaluate({'matrix':[list(map(str,x)) for x in m],'points':[list(map(str,x)) for x in p]})
  assert r['transformed']==[list(map(str,x)) for x in ref];pts+=len(p)
  g=inv3(h)
  if g is None:assert r['inverse'] is None;singular+=1
  else:
   assert r['inverse']==[list(map(str,x)) for x in g[:2]];invertible+=1
   for x,y in zip(p,ref):assert mult(g,list(y)+[F(1)])[:2]==tuple(x)
  if i<60:
   assert all(float(x[0])-float(x[1])==0.0 and y[0]!=0 for x,y in zip(p,ref));lost+=len(p)
 q=0
 with localcontext() as c:
  c.prec=180
  for i in range(120):
   v=F(i-60,2 if i<60 else 7);p=i%7
   for mode,dmode in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
    ref=(D(v.numerator)/D(v.denominator)).quantize(D(10)**-p,rounding=dmode)
    if ref==0:ref=abs(ref)
    assert round_value(v,p,mode)==format(ref,f'.{p}f');q+=1
 masks=0
 for mask in range(64):
  it=[];expected=[]
  for i in range(3):
   x={'id':str(i)}
   if mask&(1<<(2*i)):x['x']=str(i)
   if mask&(1<<(2*i+1)):x['y']=str(-i)
   it.append(x);expected.append([str(i+1),str(-i-1)] if 'x'in x and 'y'in x else None)
  r=sparse({'matrix':[['1','0','1'],['0','1','-1']],'items':it,'places':0,'mode':'half_even'})
  assert [r['transformed'] for r in r['records']]==expected and r['complete']==sum(x is not None for x in expected);masks+=1
 maxr=evaluate({'matrix':[['1','0','1/3'],['0','1','-1/3']],'points':[[str(i),str(-i)] for i in range(64)]})
 assert maxr['transformed']==[[str(F(i)+F(1,3)),str(F(-i)-F(1,3))] for i in range(64)]
 return {'source_sha256':{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ('affine.py','display.py','sparse_affine.py')},'matrices':cases,'point_checks':pts,'invertible':invertible,'singular':singular,'naive_float_cancellation_cases':lost,'decimal_rounding_controls':q,'sparse_masks':masks,'max_points':64,'mismatches':0,'scope':'isolated abstract layout arithmetic, no physical coordinates or real-world inference'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
