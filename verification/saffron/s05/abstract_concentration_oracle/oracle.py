from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from itertools import product,combinations
import json
from concentration import evaluate
from concentration_display import evaluate as display
from sparse_concentration import evaluate as sparse
def expected(v):
 total=sum(v,F(0))
 return sum((abs(a-b) for a,b in combinations(v,2)),F(0))/(len(v)*total) if total else None
def check(a):
 v=list(map(F,a));r=evaluate(dict(values=a));g=expected(v)
 assert r['gini']==(str(g) if g is not None else None)
 if g is not None:
  s=sorted(v);total=sum(s)
  for i,row in enumerate(r['rows'],1):assert F(row['cumulative_share'])==sum(s[:i])/total
 return g
def main():
 cases=0;losses=0;rounding=0;masks=0
 for n in range(1,6):
  for a in product(('0','1/3','2','7'),repeat=n):
   g=check(list(a));cases+=1
 for i in range(60):
  a=[str(10**22+i),str(10**22+i+1)]
  g=check(a);assert g>0
  if float(a[0])==float(a[1]):losses+=1
  cases+=1
 for a in [['0']*63+['1'],['1/7']*64,['0']*64]:check(a);cases+=1
 for a,p,m in product((['0','1','3'],['1/7','2/3','8/9'],['0'],['3','3']), (0,1,2,17,32), ('half_even','half_up')):
  r=display(dict(values=a,places=p,mode=m));pr=r['presentation']
  with localcontext() as c:
   c.prec=1800
   def compare(x,d):
    nonlocal rounding
    if x is None:assert d is None;return
    x=F(x);want=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=='half_even' else ROUND_HALF_UP)
    assert F(d)==F(want);rounding+=1
   compare(r['gini'],pr['gini_display'])
   for x,y in zip(r['rows'],pr['rows']):
    for k in ('population_share','cumulative_share'):compare(x[k],y[k+'_display'])
 for mask in range(64):
  items=[dict(id=str(i),**({'value':str(i)} if mask>>i&1 else {})) for i in range(6)]
  r=sparse(dict(items=items,places=2,mode='half_even'));v=[F(i) for i in range(6) if mask>>i&1]
  assert r['observed']==len(v) and r['complete']==(len(v)==6)
  if v:
   g=expected(v);assert r['observed_result']['gini']==(str(g) if g is not None else None)
  else:assert r['observed_result'] is None
  masks+=1
 # Wrong pair denominator is detectably different, not a valid convention here.
 a=list(map(F,('0','1','3')));assert expected(a)==F(1,2) and sum(abs(x-y) for x,y in combinations(a,2))/(2*len(a)*sum(a))!=expected(a)
 print(json.dumps(dict(evidence='actual isolated',pairwise_cases=cases,decimal_comparisons=rounding,sparse_masks=masks,naive_float_collapses=losses,wrong_denominator_rejected=True,mismatches=0,scope='abstract nonnegative equally weighted inputs only'),sort_keys=True))
if __name__=='__main__':main()
