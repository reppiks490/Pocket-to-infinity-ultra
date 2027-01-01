"""Independent expanded quantile sample oracle, synthetic integer weights only."""
from fractions import Fraction as F
from math import lcm
from itertools import product
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
import json
from cdf_distance import evaluate
from cdf_display import evaluate as display
from sparse_cdf import evaluate as sparse
def expected(rows):
 a=sum(a for _,a,_ in rows);b=sum(b for _,_,b in rows)
 if not a or not b:return None,None
 n=lcm(a,b);left=sorted(x for x,w,_ in rows for _ in range(w*n//a));right=sorted(x for x,_,w in rows for _ in range(w*n//b))
 area=sum((abs(x-y) for x,y in zip(left,right)),F(0))/n
 ks=max(abs(F(sum(v<=x for v in left),n)-F(sum(v<=x for v in right),n)) for x,_,_ in rows)
 return str(area),str(ks)
def data(rows):return [dict(point=str(x),a=str(a),b=str(b)) for x,a,b in rows]
def check(rows):
 r=evaluate(dict(items=data(rows)));assert (r['cdf_area'],r['max_cdf_difference'])==expected(rows);return r
def main():
 cases=loss=rounds=masks=0
 for weights in product(range(3),repeat=6):
  rows=[(F(x),weights[2*i],weights[2*i+1]) for i,x in enumerate((-3,0,7))]
  check(rows);cases+=1
 for i in range(60):
  rows=[(F(10**22+i),1,0),(F(10**22+i+1),0,1)]
  r=check(rows);assert r['cdf_area']=='1';loss+=float(rows[0][0])==float(rows[1][0]);cases+=1
 check([(F(i),1 if i==0 else 0,1 if i==63 else 0) for i in range(64)]);cases+=1
 for rows,p,m in product(([(F(0),1,0),(F(2),1,1),(F(5),0,1)],[(F(-4),0,2),(F(1),3,1)],[(F(1),0,1)]),(0,1,2,32),('half_even','half_up')):
  r=display(dict(items=data(rows),places=p,mode=m));pr=r['presentation']
  def rnd(x):
   f=F(x)
   with localcontext() as c:
    c.prec=150
    return F((Decimal(f.numerator)/Decimal(f.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=='half_even' else ROUND_HALF_UP))
  if r['cdf_area'] is None:assert pr['area_display'] is None;continue
  assert F(pr['area_display'])==rnd(r['cdf_area']);rounds+=1
  area=F(0)
  for x,y in zip(r['rows'],pr['rows']):
   for k in ('cdf_a','cdf_b','difference'):assert F(y[k+'_display'])==rnd(x[k]);rounds+=1
   if x['next_width'] is not None:area+=abs(rnd(x['cdf_a'])-rnd(x['cdf_b']))*F(x['next_width'])
  assert F(pr['rounded_cdf_area'])==area and abs(F(pr['area_error']))<=F(pr['area_error_bound'])
 for bits in product((0,1),repeat=6):
  items=[dict(id=str(i),point=str(i),**({'a':str(i)} if bits[i*2] else {}),**({'b':str(2-i)} if bits[i*2+1] else {})) for i in range(3)]
  r=sparse(dict(items=items,places=1,mode='half_even'));rows=[(F(x['point']),int(x['a']),int(x['b'])) for x in items if 'a' in x and 'b' in x];assert r['paired']==len(rows)
  if rows:assert (r['observed_result']['cdf_area'],r['observed_result']['max_cdf_difference'])==expected(rows)
  else:assert r['observed_result'] is None
  masks+=1
 assert expected([(F(0),1,0),(F(5),0,1)])==('5','1') # dropping actual spacing would yield 1.
 print(json.dumps(dict(quantile_cases=cases,decimal_checks=rounds,sparse_masks=masks,naive_float_collapses=loss,unit_spacing_mutant_rejected=True,mismatches=0,scope='actual isolated synthetic scalar distribution arithmetic'),sort_keys=True))
if __name__=='__main__':main()
