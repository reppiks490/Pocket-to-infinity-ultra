"""Independent direct polynomial sums and exact basis-perturbation determinacy."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
import random,json,hashlib
from pathlib import Path
from polynomial_calculus import evaluate
from calculus_display import display
from sparse_calculus import sparse
KEYS=("value_at_start","value_at_end","derivative_at_start","derivative_at_end","signed_integral")
def ref(c,a,b):
    def v(x):return sum((y*x**i for i,y in enumerate(c)),F(0))
    def der(x):return sum((i*y*x**(i-1) for i,y in enumerate(c) if i),F(0))
    return dict(zip(KEYS,(v(a),v(b),der(a),der(b),sum((y*(b**(i+1)-a**(i+1))/F(i+1) for i,y in enumerate(c)),F(0)))))
def obj(c,a,b):return {"coefficients":list(map(str,c)),"bounds":[str(a),str(b)]}
def main():
    rng=random.Random(7705);cases=checks=decimal=loss=masked=mutants=0
    for i in range(220):
        c=[F(rng.randint(-30,30),rng.randint(1,11)) for _ in range(rng.randrange(1,19))];a,b=[F(rng.randint(-15,15),rng.randint(1,7)) for _ in range(2)]
        r=evaluate(obj(c,a,b));q=ref(c,a,b);assert all(F(r[k])==q[k] for k in KEYS);checks+=5
        mid=(a+b)/2;assert ref(c,a,mid)["signed_integral"]+ref(c,mid,b)["signed_integral"]==q["signed_integral"];checks+=1
        p=i%7;m="half_up" if i%2 else "half_even";dr=display({**obj(c,a,b),"places":p,"mode":m})
        with localcontext() as ctx:
            ctx.prec=400;quant=Decimal(1).scaleb(-p)
            for k,x in q.items():
                cell=dr["metrics"][k];y=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(quant,rounding=ROUND_HALF_UP if m=="half_up" else ROUND_HALF_EVEN)
                assert Decimal(cell["display"])==y and F(cell["display_minus_exact"])==F(cell["display"])-x;decimal+=2
        cases+=1
    for mask in range(64):
        for a,b in ((F(-1),F(1)),(F(0),F(0)),(F(0),F(1))):
            c=[F(i-2) if mask>>i&1 else None for i in range(6)]
            z=sparse(dict(coefficients=[{"value":str(v)} if v is not None else {} for v in c],bounds=[str(a),str(b)],places=2,mode="half_even"))
            base=[v if v is not None else F(0) for v in c];q=ref(base,a,b)
            effects={}
            for i,v in enumerate(c):
                if v is None:
                    v2=base.copy();v2[i]=F(1);effects[i]=ref(v2,a,b)
            for k in KEYS:
                unknown=[i for i,v in effects.items() if v[k]!=q[k]];f=z["functionals"][k]
                assert f["unknown_influential_degrees"]==unknown and F(f["known_subtotal"])==q[k]
                assert f["full"]==(None if unknown else str(q[k]));checks+=3
                mutants+=int(bool(effects) and not unknown)
            masked+=1;cases+=1
    for i in range(60):
        y=100000000000+i;d={"coefficients":[str(-y),"1"],"bounds":[str(y),f"{y}.000000000001"]};r=evaluate(d);q=ref(list(map(F,d["coefficients"])),*map(F,d["bounds"]));assert F(r["signed_integral"])==q["signed_integral"]==F(1,2*10**24);checks+=1;cases+=1;loss+=int(float(d["bounds"][0])==float(d["bounds"][1]))
    c=[F(1)]*32;r=evaluate(obj(c,F(0),F(1)));assert F(r["signed_integral"])==sum(F(1,i+1) for i in range(32)) and r["derivative_at_end"]=="496";checks+=2;cases+=1
    assert loss==60 and mutants>0
    return dict(cases=cases,exact_checks=checks,decimal_checks=decimal,sparse_mask_queries=masked,naive_all_unknown_counterexamples=mutants,naive_float_collapse=loss,mismatches=0,source_sha256={n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in ("polynomial_calculus.py","calculus_display.py","sparse_calculus.py")},scope="Independent direct monomial arithmetic and basis perturbations; formal abstract inputs only")
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
