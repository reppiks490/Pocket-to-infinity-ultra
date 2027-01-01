"""Independent exhaustive corner oracle for bounded abstract weighted means."""
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_FLOOR,ROUND_CEILING
from itertools import product
from random import Random
import json
from weighted_range import evaluate
from weighted_display import presentation
from sparse_weighted import evaluate as sparse
def row(a,b,c,d):return dict(value_low=str(a),value_high=str(b),weight_low=str(c),weight_high=str(d))
def main():
 rnd=Random(417);cases=corners=naive=0
 def verify(rs):
  nonlocal cases,corners,naive
  rows=[tuple(F(r[k]) for k in ('value_low','value_high','weight_low','weight_high')) for r in rs]
  vals=[]
  for ws in product(*[(c,d) for a,b,c,d in rows]):
   den=sum(ws)
   if den:
    vals.extend([sum(w*r[i] for w,r in zip(ws,rows))/den for i in (0,1)]);corners+=2
  r=evaluate(dict(rows=rs))
  assert (r['minimum'],r['maximum'])==((str(min(vals)),str(max(vals))) if vals else (None,None))
  assert r['zero_total_possible']==all(q[2]==0 for q in rows)
  assert r['positive_total_possible']==any(q[3]>0 for q in rows)
  if vals and r['weight_low']!='0':
   w=[q[2] for q in rows];naive_low=sum(q[0]*x for q,x in zip(rows,w))/sum(w)
   if str(naive_low)!=r['minimum']:naive+=1
  cases+=1
 for i in range(256):
  rs=[]
  for j in range(1+i%8):
   a=F(rnd.randint(-20,20),rnd.randint(1,5));b=a+F(rnd.randint(0,10),rnd.randint(1,5));c=F(rnd.randint(0,3),rnd.randint(1,4));d=c+F(rnd.randint(0,8),rnd.randint(1,6));rs.append(row(a,b,c,d))
  verify(rs);verify(list(reversed(rs)))
 for i in range(60):
  n=10**20+i;verify([row(n,n+1,1,1),row(-n,-n+1,1,1)])
 verify([row(0,0,0,0)]);verify([row(0,1,0,2),row(2,3,0,3)])
 r=evaluate(dict(rows=[row(0,1,0,1)]*64));assert (r['minimum'],r['maximum'])==('0','1') and r['zero_total_possible']
 checks=0
 with localcontext() as c:
  c.prec=120
  for a,b,p,m in product([F(-3,2),F(-1,2),F(0),F(1,2),F(3,2)],[F(-1,2),F(0),F(1,2),F(3,2)],range(4),['half_even','half_up']):
   if a>b:continue
   r=presentation(str(a),str(b),p,m);q=D(1).scaleb(-p);x=D(a.numerator)/D(a.denominator);y=D(b.numerator)/D(b.denominator);mode=ROUND_HALF_EVEN if m=='half_even' else ROUND_HALF_UP
   assert D(r['outward_minimum'])==x.quantize(q,rounding=ROUND_FLOOR) and D(r['outward_maximum'])==y.quantize(q,rounding=ROUND_CEILING)
   n=x.quantize(q,rounding=mode);z=y.quantize(q,rounding=mode)
   assert (r['certified_display'] is None)==(n!=z)
   if n==z:assert D(r['certified_display'])==n
   checks+=3
 ids=[str(i) for i in range(6)]
 for mask in range(64):
  rs=[dict(id=i,value=row(0,1,0,1)) for j,i in enumerate(ids) if mask>>j&1]
  r=sparse(dict(declared_ids=ids,records=rs,places=2,mode='half_even'))
  assert r['observed']==len(rs) and r['complete']==(mask==63)
  assert (r['complete_range'] is None)==(mask!=63)
 bad=evaluate(dict(rows=[row(0,1,1,3),row(4,5,1,3)]))
 assert bad['minimum']!='2' and bad['minimum']=='1'
 print(json.dumps(dict(abstract_cases=cases,exhaustive_corners=corners,naive_fixed_lower_weight_disagreements=naive,decimal_checks=checks,sparse_masks=64,high_offset_controls=60,wrong_weight_mutant_rejected=True,mismatches=0,scope='synthetic independent abstract closed boxes, no actual value inference, not installed host'),sort_keys=True))
if __name__=='__main__':main()
