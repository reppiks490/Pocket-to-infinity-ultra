"""Independent exact elementary unit-cell count oracle for abstract geometry."""
import random,itertools,math,json,hashlib
from fractions import Fraction as F
from pathlib import Path
PINS={'rectangle_coverage.py':'6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73','rect_round.py':'a29f2d637cfb15e7b721ae9aa6381bc0afab0eadd353db3a1ee437ef28c34a2a','rect_sparse.py':'eb24e2238f12c1a8a90f75de4d2103f318b2e965b0ff46ea9b831faf419f4f7e'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from rectangle_coverage import measure
from rect_round import report
from rect_sparse import audit
def data(boxes,scale=F(1),offset=0):
 return dict(rectangles=[dict(id=f'r{i}',**{k:str(F(v)*scale+offset)for k,v in zip(('x0','y0','x1','y1'),b)})for i,b in enumerate(boxes)])
def brute(boxes):
 x0=min(x for x,y,X,Y in boxes);x1=max(X for x,y,X,Y in boxes);y0=min(y for x,y,X,Y in boxes);y1=max(Y for x,y,X,Y in boxes);counts=[0]*(len(boxes)+1)
 for x in range(x0,x1):
  for y in range(y0,y1):counts[sum(a<=x<c and b<=y<d for a,b,c,d in boxes)]+=1
 return counts
def check(boxes,scale,off):
 d=data(boxes,scale,off);r=measure(d);v=[F(x)*scale**2 for x in brute(boxes)];assert [F(row['area'])for row in r['depth_areas']]==v
 assert F(r['union_area'])==sum(v[1:]) and F(r['overlap_area'])==sum(v[2:]) and F(r['sum_area'])==sum(i*x for i,x in enumerate(v));return d,r,v
def main():
 rng=random.Random(20270101);cells=variants=0;collisions=0
 for i in range(120):
  b=[]
  for j in range(1+i%7):
   x=rng.randrange(-4,4);y=rng.randrange(-4,4);b.append((x,y,x+rng.randrange(1,5),y+rng.randrange(1,5)))
  d,r,v=check(b,F(1,3) if i%2 else F(1),10**18 if i%2 else 0);cells+=sum(brute(b));collisions+=r['float_endpoint_collision']
  assert measure(dict(rectangles=d['rectangles'][::-1]))['depth_areas']==r['depth_areas']
  if i<60:
   a=report(dict(data=d,digits=0));exact=[100*x/sum(v) for x in v];chosen=tuple(k['display_units']for k in a['depths']);opts=[z for z in itertools.product(*(sorted({math.floor(x),math.ceil(x)})for x in exact))if sum(z)==100];variants+=len(opts);assert chosen in opts
   loss=lambda z:sum(abs(x-y)for x,y in zip(z,exact));assert loss(chosen)==min(map(loss,opts))
 b=[(2*i,2*i,2*i+1,2*i+1)for i in range(32)];d,r,v=check(b,F(1),0);assert r['union_area']=='32' and r['max_depth']==1
 for mask in range(64):
  d=data([(i,0,i+2,1)for i in range(6)])
  for i,r in enumerate(d['rectangles']):
   if not mask>>i&1:r.pop('x1')
  a=audit(d);assert a['valid']==mask.bit_count()and(a['full']is not None)==(mask==63)
  if mask:
   subset=[(i,0,i+2,1)for i in range(6)if mask>>i&1];assert F(a['known']['union_area'])==sum(brute(subset)[1:])
  else:assert a['known']is None
 assert sum(brute([(0,0,2,2),(1,1,3,3)])[1:])!=8
 print(json.dumps(dict(cases=120,elementary_cells=cells,float_collisions=collisions,max_rectangles=32,max_distinct_axis_endpoints=64,display_cases=60,display_feasible_variants=variants,sparse_masks=64,mismatches=0,naive_sum_disconfirmed=True,scope='actual isolated abstract geometry only'),sort_keys=True,indent=2))
if __name__=='__main__':main()
