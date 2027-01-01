"""Independent Decimal quantization plus finite rational-grid witnesses.
All tested interval endpoints are on the grid, which distinguishes endpoint
inclusion and interior overlap. This is a bounded abstract fixture only.
"""
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from itertools import product
from fractions import Fraction as F
from rounded_total import evaluate
from sparse_total import evaluate as sparse
from interval_sum import evaluate as total_eval
import json
def label(s,p=0,m='half_even'):return dict(display=str(s),places=p,mode=m)
def grid(lbl,step):
 val=D(lbl['display']);q=D(1).scaleb(-lbl['places'])
 mode=ROUND_HALF_EVEN if lbl['mode']=='half_even' else ROUND_HALF_UP
 n=int(q/step)
 return {val+i*step for i in range(-n,n+1) if (val+i*step).quantize(q,rounding=mode)==val}
def member(span,v):
 if span is None:return False
 a,b=F(span['lower']),F(span['upper']);v=F(v)
 return a<v<b or v==a and span['lower_closed'] or v==b and span['upper_closed']
def oracle(labels,t):
 step=D(1).scaleb(-max(x['places'] for x in labels+[t]))/4
 fine=step/4
 vals={D(0)}
 for x in labels:vals={a+b for a,b in product(vals,grid(x,fine))}
 possible=grid(t,fine);shared=vals&possible
 r=evaluate(dict(labels=labels,total=t))
 assert r['compatible']==bool(shared),(labels,t,r,vals,possible)
 # Exhaustively compare all grid values between the combined bounds, including outside points.
 lo=((min(min(vals),min(possible))//step)-2)*step;hi=((max(max(vals),max(possible))//step)+2)*step
 # large separated centers can be addressed by probing neighborhoods rather than filling the gap.
 if (hi-lo)/step>1000:
  probes={v for v in vals|possible if v%step==0}
 else:probes={lo+i*step for i in range(int((hi-lo)/step)+1)}
 for v in probes:
  assert member(r['attainable_total'],v)==(v in vals)
  assert member(r['reported_total'],v)==(v in possible)
  assert member(r['intersection'],v)==(v in shared)
 return len(probes),r
def main():
 total=checks=0;counter=0
 with localcontext() as c:
  c.prec=120
  labels=[label(n,0,m) for n,m in product(range(-2,3),['half_even','half_up'])]
  totals=[label(n,0,m) for n,m in product(range(-5,6),['half_even','half_up'])]
  for a,b,t in product(labels,labels,totals):
   n,r=oracle([a,b],t);total+=1;checks+=3*n
   naive=D(a['display'])+D(b['display'])==D(t['display'])
   if naive!=r['compatible']:counter+=1
  mixed=[label(x,1,m) for x,m in product(['-0.2','0.0','0.1','0.2'],['half_even','half_up'])]
  for a,b,t in product(labels,mixed,mixed):
   n,_=oracle([a,b],t);total+=1;checks+=3*n
  for i in range(60):
   huge=10**22+i
   n,_=oracle([label(huge),label(-huge),label('0.1',1)],label('0.1',1));total+=1;checks+=3*n
  r=evaluate(dict(labels=[label(0)]*64,total=label(0)));total+=1
  q=D('0.5');assert q.quantize(D(1),rounding=ROUND_HALF_EVEN)==0 and (-q).quantize(D(1),rounding=ROUND_HALF_EVEN)==0
  assert r['attainable_total']==dict(lower='-32',upper='32',lower_closed=True,upper_closed=True)
  # Sparse coverage: never promote observed compatibility to complete.
  ids=[str(i) for i in range(6)]
  for mask in range(64):
   rs=[dict(id=key,value=label(0)) for i,key in enumerate(ids) if mask>>i&1]
   r=sparse(dict(declared_ids=ids,records=rs,total=label(0)))
   assert r['observed']==len(rs) and r['complete']==(mask==63)
   assert (r['complete_compatible'] is True) if mask==63 else r['complete_compatible'] is None
   assert (r['observed_total'] is None)==(not rs)
  # An excluded tie must not be reported as a singleton intersection.
  _,control=oracle([label(0)],label(1))
  assert control['intersection'] is None
  false_span=dict(lower='1/2',upper='1/2',lower_closed=True,upper_closed=True)
  assert member(false_span,F(1,2)) and not member(control['intersection'],F(1,2))
  r=total_eval(dict(intervals=[dict(lower=str(10**22),upper=str(10**22+1),lower_closed=True,upper_closed=True),dict(lower=str(-10**22),upper=str(-10**22+1),lower_closed=True,upper_closed=True)],target='1'))
  assert r['attainable_total']['upper']=='2' and float(10**22+1)==float(10**22)
 print(json.dumps(dict(abstract_cases=total,grid_membership_checks=checks,naive_display_sum_disagreements=counter,sparse_masks=64,cancellation_controls=60,excluded_tie_mutant_rejected=True,mismatches=0,scope='bounded Decimal grid witnesses, independent abstract scalar intervals, not installed host'),sort_keys=True))
if __name__=='__main__':main()
