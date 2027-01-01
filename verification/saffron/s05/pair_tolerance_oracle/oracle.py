"""Independent exact inequality and Decimal display counterfactual oracle."""
import json,random,itertools
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from pair_tolerance import compare,evaluate
from tolerance_display import evaluate as display
from sparse_tolerance import sparse
def want(x,y,a,r):
    e=abs(y-x);rel=r*abs(x);ap=e<=a;rp=e<=rel
    return (ap or rp,ap,rp,str(y-x),str(e),str(e/abs(x)) if x else None,str(max(a,rel)-e))
def main():
    pool=['-5/2','-1','-1/3','-0.05','0','0.049','0.051','1/3','1','5/2']
    tol=[('0','0'),('0.01','0'),('0.1','0.1'),('0','1/10')]
    cases=[(x,y,a,r) for x,y in itertools.product(pool,repeat=2) for a,r in tol]
    for i in range(60):
        n=999999999900+i;cases.append((str(n),f'{n-1}.999999999999','0','0'))
    rng=random.Random(2248)
    for _ in range(180):
        cases.append((f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}',f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}','1/100','1/1000'))
    checks=fp=ff=wrong_float=0
    with localcontext() as ctx:
      ctx.prec=110
      for x,y,a,r in cases:
        xf,yf,af,rf=map(F,(x,y,a,r));w=want(xf,yf,af,rf);z=compare(xf,yf,af,rf)
        assert tuple(z[k] for k in ('within','absolute_pass','relative_pass','signed_error','abs_error','relative_error','margin'))==w
        if float(xf)==float(yf) and xf!=yf and af==rf==0:wrong_float+=1
        for p in (0,1,2,12,40):
          for name,mode in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
            def q(v):return (Decimal(v.numerator)/Decimal(v.denominator)).quantize(Decimal(1).scaleb(-p),rounding=mode)
            u,v=q(xf),q(yf);actual=display({'pairs':[{'reference':x,'candidate':y}],'absolute':a,'relative':r,'places':p,'mode':name})['records'][0]
            d=want(F(u),F(v),af,rf)
            assert actual['within']==w[0] and actual['display_within']==d[0] and actual['display_margin']==d[-1]
            assert F(actual['display_reference'])==F(u) and F(actual['display_candidate'])==F(v)
            effect='unchanged' if w[0]==d[0] else 'apparent_false_pass' if d[0] else 'apparent_false_fail'
            assert actual['decision_effect']==effect
            fp+=effect=='apparent_false_pass';ff+=effect=='apparent_false_fail';checks+=1
    masks=0
    for mask in range(256):
      pairs=[{k:v for j,(k,v) in enumerate((('reference','0'),('candidate','0.051'))) if mask>>(2*i+j)&1} for i in range(4)]
      z=sparse({'pairs':pairs,'absolute':'0.01','relative':'0','places':1,'mode':'half_even'})
      known=sum(mask>>(2*i)&3==3 for i in range(4));assert z['observed_pairs']==known and z['coverage']==str(F(known,4));assert z['full_passed']==(0 if known==4 else None)
      masks+=1
    assert fp and ff and wrong_float==60
    return dict(exact_cases=len(cases),display_cases=checks,apparent_false_pass=fp,apparent_false_fail=ff,naive_float_false_equal=wrong_float,sparse_masks=masks,mismatches=0,scope='Independent reference-based OR comparison and high precision Decimal rounding, supplied abstract pairs. Counterfactual rounded display differences are not a recommendation or host proof.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
