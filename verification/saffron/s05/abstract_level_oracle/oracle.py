"""Independent sampled rational membership for abstract equality preimages."""
import json
from fractions import Fraction as F
from itertools import product
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from level_set import evaluate
from level_display import evaluate as display
from sparse_level import evaluate as sparse
def membership(x,y,q):
 if q in x:return y[x.index(q)]==0
 for i in range(len(x)-1):
  if x[i]<q<x[i+1]:
   if y[i] is None or y[i+1] is None:return False
   return (x[i+1]-q)*y[i]+(q-x[i])*y[i+1]==0
 return False
def verify(x,y,c):
 for j in range(-1,4*len(x)-2):
  q=x[0]+F(j,2)
  actual=any(F(z['lower'])<=q<=F(z['upper']) for z in c)
  assert actual==membership(x,y,q)
 for a,b in zip(c,c[1:]):assert F(a['upper'])<F(b['lower'])
 return 4*len(x)-1
def main():
 cases=checks=loss=rounds=masks=0
 x=[F(2*i) for i in range(5)]
 for y in product((-1,0,1),repeat=5):
  r=evaluate(dict(points=[dict(x=str(a),y=str(b)) for a,b in zip(x,y)],target='0'))
  checks+=verify(x,list(y),r['components']);cases+=1
 for i in range(60):
  a=10**22+i;r=evaluate(dict(points=[dict(x=str(a),y='-1'),dict(x=str(a+1),y='1')],target='0'))
  assert F(r['components'][0]['lower'])==F(2*a+1,2)
  loss+=float(a)==float(a+1);cases+=1
 x64=[F(2*i) for i in range(64)];y64=[(-1)**i for i in range(64)]
 r=evaluate(dict(points=[dict(x=str(a),y=str(b)) for a,b in zip(x64,y64)],target='0'));checks+=verify(x64,y64,r['components']);cases+=1
 for a,b,p,m in product(('-3/2','-1/10','0','1/10'),('2/10','1/2','2'),(0,1,2,32),('half_even','half_up')):
  r=display(dict(points=[dict(x=a,y='0'),dict(x=b,y='0')],target='0',places=p,mode=m));row=r['presentation']['rows'][0]
  with localcontext() as ctx:
   ctx.prec=100
   for x,k in [(F(a),'lower_display'),(F(b),'upper_display')]:
    want=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if m=='half_even' else ROUND_HALF_UP)
    assert F(row[k])==F(want);rounds+=1
  assert row['collapsed_interval']==(row['lower_display']==row['upper_display'])
  assert abs(F(row['width_error']))<=F(1,10**p)
 x=[F(2*i) for i in range(6)]
 for bits in product((0,1),repeat=6):
  y=[(i%3)-1 if bits[i] else None for i in range(6)]
  items=[dict(id=str(i),x=str(x[i]),**({'y':str(y[i])} if y[i] is not None else {})) for i in range(6)]
  r=sparse(dict(items=items,target='0',places=2,mode='half_even'));checks+=verify(x,y,r['observed_result']['components']);masks+=1
 # Verify a false bridge is rejected by independent predicate.
 assert not membership([F(0),F(2),F(4)],[0,None,0],F(2))
 print(json.dumps(dict(full_cases=cases,membership_checks=checks,decimal_checks=rounds,sparse_masks=masks,naive_float_collapses=loss,false_bridge_rejected=True,mismatches=0,scope='actual isolated abstract equality preimages'),sort_keys=True))
if __name__=='__main__':main()
