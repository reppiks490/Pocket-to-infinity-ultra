import json,random,itertools
from fractions import Fraction as F
from math import comb
from decimal import Decimal,localcontext,ROUND_FLOOR,ROUND_CEILING
from bernstein import evaluate
from bernstein_display import enclose
from sparse_bernstein import sparse
def expand(b):
    n=len(b)-1
    return [sum((b[i]*comb(n,i)*comb(n-i,j-i)*(-1)**(j-i) for i in range(j+1)),F(0)) for j in range(n+1)]
def main():
    rng=random.Random(2348);pool=['-2','-1/3','0','1/3','1','2']
    cases=[(list(a),4) for a in itertools.product(pool,repeat=3)]
    for i in range(120):
        n=i%13;k=1+i%(n+1);cases.append(([f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}' for _ in range(k)],n))
    cases += [(['0','1','-1'],2),(['1']*13,12),(['0'],0)]
    queries=[f'{i}/12' for i in range(13)]
    coeff_checks=eval_checks=display_checks=tight=0
    with localcontext() as ctx:
      ctx.prec=240
      for a,n in cases:
        r=evaluate({'power':a,'degree':n,'queries':queries});power=list(map(F,a))+[F(0)]*(n+1-len(a))
        b,l,h=(list(map(F,r[x])) for x in ('bernstein','left','right'))
        assert expand(b)==power
        assert expand(l)==[power[j]/(2**j) for j in range(n+1)]
        assert expand(h)==[sum((power[i]*comb(i,j)/2**i for i in range(j,n+1)),F(0)) for j in range(n+1)]
        coeff_checks+=3*(n+1)
        assert l[-1]==h[0] and l[0]==b[0] and h[-1]==b[-1]
        g=list(map(F,r['global_bounds']));s=list(map(F,r['subdivision_bounds']));assert g[0]<=s[0]<=s[1]<=g[1];tight+=s!=g
        for item in r['queries']:
            t=F(item['t']);v=sum((b[i]*comb(n,i)*t**i*(1-t)**(n-i) for i in range(n+1)),F(0));assert v==F(item['value'])
            t2=2*t if t<=F(1,2) else 2*t-1;u=l if t<=F(1,2) else h
            assert sum((u[i]*comb(n,i)*t2**i*(1-t2)**(n-i) for i in range(n+1)),F(0))==v
            eval_checks+=2
        for label in ('global','left','right','subdivision'):
            pair=r[label+'_bounds'];lo,hi=map(F,pair)
            for p in (0,2,12,40):
                z=enclose(pair,p)
                u=(Decimal(lo.numerator)/Decimal(lo.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_FLOOR)
                v=(Decimal(hi.numerator)/Decimal(hi.denominator)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_CEILING)
                assert F(z['display'][0])==F(u) and F(z['display'][1])==F(v)
                assert F(u)<=lo<=hi<=F(v);display_checks+=2
    masks=0
    for mask in range(1<<7):
      raw=[{'value':str(j)} if mask>>j&1 else {} for j in range(7)];z=sparse({'coefficients':raw,'degree':8,'queries':['0','1/2'],'places':2})
      assert z['observed_coefficients']==mask.bit_count() and z['complete']==(mask==127)
      assert z['queries'][0]['full_value']==('0' if mask&1 else None)
      assert (z['queries'][1]['full_value'] is not None)==(mask==127)
      assert (z['global_bounds'] is not None)==(mask==127);masks+=1
    assert tight>0
    return dict(polynomials=len(cases),coefficient_checks=coeff_checks,exact_query_checks=eval_checks,display_endpoint_checks=display_checks,tighter_subdivision_cases=tight,sparse_masks=masks,mismatches=0,scope='Independent formal binomial expansion and abstract unit-interval arithmetic, no exact-extrema claim, extrapolation, physical/targeting/predictive/financial use or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
