"""Independent modular divisibility and Decimal quantization oracle."""
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from fractions import Fraction
import json,random
from decimal_representation import describe
from decimal_display import rounded
from sparse_decimal import sparse
def main():
    r=random.Random(2218)
    vals=[Fraction(a,b) for a in range(-10,11) for b in range(1,64)]
    vals += [Fraction(r.randrange(-999999999999,999999999999),r.randrange(1,999999999999)) for _ in range(240)]
    vals += [Fraction(1,2**k) for k in range(1,40)] + [Fraction(-1,2**k) for k in range(1,40)]
    vals += [Fraction(999999999998*10**12+i,10**12) for i in range(1,61)]
    exact_checks=round_checks=wrong_float=0
    with localcontext() as c:
        c.prec=110
        for x in vals:
            n,d=x.numerator,x.denominator
            k=next((i for i in range(41) if (n*10**i)%d==0),None);a=describe(x)
            assert a['minimum_places']==k and a['terminates']==(k is not None)
            if k is not None:
                assert Fraction(a['decimal'])==x and (k==0 or len(a['decimal'].split('.')[1])==k)
            else:assert a['decimal'] is None
            exact_checks+=1
            z=Decimal(n)/Decimal(d)
            for p in (0,1,2,12,39,40):
                for name,mode in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                    want=z.quantize(Decimal(1).scaleb(-p),rounding=mode)
                    if not want:want=abs(want)
                    got=rounded(x,p,name)
                    assert got['display']==format(want,'f') and Fraction(got['error'])==Fraction(want)-x
                    assert abs(Fraction(got['error']))<=Fraction(1,2*10**p)
                    assert got['rounded']==(Fraction(want)!=x) and got['tie']==(abs(x)*10**p%1==Fraction(1,2))
                    round_checks+=1
            if Fraction(str(float(x)))!=x and abs(x)>10**11:wrong_float+=1
    pool=['0','-1/8','1/3','-0.005','1/549755813888',None,False,'  ','x'];sparse_checks=0
    for mask in range(1<<7):
        raw=[{'value':pool[i]} if mask>>i&1 else {} for i in range(7)]
        got=sparse({'positions':raw,'places':2,'mode':'half_even'})
        observed=[Fraction(pool[i]) for i in range(5) if mask>>i&1]
        assert got['observed_count']==len(observed) and got['coverage']==str(Fraction(len(observed),7))
        assert got['full_exact_count'] is None and got['full_max_abs_error'] is None
        assert got['observed_max_abs_error'] is None if not observed else got['observed_max_abs_error'] is not None
        sparse_checks+=1
    assert wrong_float>=60 and describe(Fraction(1,2**39))['minimum_places']==39
    assert rounded(Fraction(-5,2),0,'half_even')['display']=='-2' and rounded(Fraction(-5,2),0,'half_up')['display']=='-3'
    return dict(exact_values=exact_checks,rounding_cases=round_checks,sparse_masks=sparse_checks,naive_float_conversion_losses_at_large_magnitude=wrong_float,mismatches=0,scope='Independent integer divisibility and high precision Decimal offline oracle for bounded abstract rationals; no inferential precision or host parity.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
