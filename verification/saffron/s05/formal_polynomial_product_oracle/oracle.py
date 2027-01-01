"""Independent formal polynomial identity and sparse-product oracle."""
import random,json,itertools
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from polynomial_product import evaluate
from product_display import display
from sparse_product import sparse
def horner(coeff,x):
    r=F(0)
    for v in reversed(coeff):r=r*x+F(v)
    return r
def main():
    rng=random.Random(731548)
    cases=[]
    for _ in range(180):
        cases.append(([str(F(rng.randrange(-30,31),rng.randrange(1,13))) for i in range(rng.randrange(1,9))],[str(F(rng.randrange(-30,31),rng.randrange(1,13))) for i in range(rng.randrange(1,9))]))
    for i in range(60):cases.append(([str(100000000000+i),str(F(1,999999999989-i)),str(-100000000000-i)],["1","1","1"]))
    cases.append((["1"]*32,["1"]*32));cases.append((["-1","0"]*16,["2","-1"]*16))
    eval_checks=round_checks=naive=0
    for ci,(a,b) in enumerate(cases):
        r=evaluate({"left":a,"right":b});v=r["coefficients"];n=len(a)+len(b)-1
        assert len(v)==n and r["total_terms"]==len(a)*len(b)
        # n distinct rational x values uniquely determine a polynomial of degree < n.
        for k in range(n):
            x=F(k-(n//2),7)
            assert horner(v,x)==horner(a,x)*horner(b,x),(ci,k)
            eval_checks+=1
        if 180<=ci<240:
            # A conventional float accumulator loses the central residual.
            f=float(F(a[0]))+float(F(a[1]))+float(F(a[2]));naive+=int(f==0 and F(v[2])!=0)
        if ci<180:
            p=ci%7;m="half_even" if ci%2 else "half_up"
            rr=display({"left":a,"right":b,"places":p,"mode":m})
            with localcontext() as c:
                c.prec=110
                rm=ROUND_HALF_EVEN if m=="half_even" else ROUND_HALF_UP
                for q,item in zip(v,rr["display_coefficients"]):
                    f=F(q);d=(Decimal(f.numerator)/Decimal(f.denominator)).quantize(Decimal(1).scaleb(-p),rounding=rm)
                    assert F(item["display"])==F(d)
                    round_checks+=1
    a=[F(0),F(1,3),F(-2)];b=[F(2),F(0),F(3,5)];sparse_checks=0
    for mask in range(64):
        lo={str(i):str(v) for i,v in enumerate(a) if mask&(1<<i)}
        ro={str(i):str(v) for i,v in enumerate(b) if mask&(1<<(3+i))}
        r=sparse({"left":{"length":3,"values":lo},"right":{"length":3,"values":ro},"places":3,"mode":"half_even"})
        for k,row in enumerate(r["coefficients"]):
            # Enumerate all Cartesian labels, independently filter by degree and observed masks.
            pairs=[(i,j) for i,j in itertools.product(range(3),repeat=2) if i+j==k]
            valid=[a[i]*b[j] for i,j in pairs if str(i) in lo and str(j) in ro]
            assert row["required_terms"]==len(pairs)
            assert row["observed_terms"]==len(valid)
            assert row["known_sum"]==(str(sum(valid,F(0))) if valid else None)
            assert (row["full"] is not None)==(len(valid)==len(pairs))
            sparse_checks+=4
    a,b=cases[0];bad=evaluate({"left":a,"right":b})["coefficients"];bad[0]=str(F(bad[0])+1)
    assert horner(bad,F(0))!=horner(a,F(0))*horner(b,F(0))
    print(json.dumps({"cases":len(cases),"identity_evaluations":eval_checks,"decimal_checks":round_checks,"sparse_masks":64,"sparse_checks":sparse_checks,"naive_float_cancellations":naive,"wrong_coefficient_detected":True,"mismatches":0,"scope":"Formal abstract polynomial identity and coverage only; not physical signal or forecasting."},sort_keys=True,indent=2))
if __name__=="__main__":main()
