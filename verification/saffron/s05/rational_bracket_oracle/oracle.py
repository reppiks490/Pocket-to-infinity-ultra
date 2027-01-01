import json,random,hashlib
from fractions import Fraction as F
from pathlib import Path
from approx import evaluate as app
from tolerance import evaluate as tol
from sparse import evaluate as batch

def min_bound(x,t,m):
    if abs(x.limit_denominator(m)-x)>t:return None
    a,b=1,m
    while a<b:
        c=(a+b)//2
        if abs(x.limit_denominator(c)-x)<=t:b=c
        else:a=c+1
    return a
def run():
    rng=random.Random(58); checks=0; brackets=0; naive=0
    for i in range(124):
        # large signed translations and small rational residuals
        o=(10**30 if i%2==0 else -10**30) if i<80 else 0
        x=F(o)+F(rng.randrange(-300,301),rng.randrange(2,521))
        m=[1,7,67,4096][i%4]
        a=app({"value":str(x),"max_denominator":m})
        y,l,u=map(F,(a["nearest"],a["lower"],a["upper"]))
        assert l<=x<=u and max(l.denominator,u.denominator,y.denominator)<=m
        if l!=u:
            assert u.numerator*l.denominator-l.numerator*u.denominator==1
            assert l.denominator+u.denominator>m
            brackets+=1
        else: assert l==x
        assert abs(y-x)==abs(x.limit_denominator(m)-x)
        assert F(a["error"])==y-x
        if F(float(x))!=x:naive+=1
        for t in (F(0),F(1,99),F(1,2)):
            r=tol({"value":str(x),"tolerance":str(t),"max_denominator":m})
            d=min_bound(x,t,m)
            assert r["denominator"]==d
            if d is None:assert r["candidate"] is None and r["error"] is None
            else:
                z=F(r["candidate"]);assert abs(z-x)<=t and z.denominator==d
                assert abs(z-x)==abs(x.limit_denominator(d)-x)
            checks+=1
    for mask in range(64):
        items=[{"id":str(i),**({"value":"1/3" if i%2 else "0"} if mask>>i&1 else {})} for i in range(6)]
        r=batch({"items":items,"tolerance":"0","max_denominator":2})
        o=mask.bit_count();f=sum(bool(mask>>i&1) for i in (0,2,4))
        assert r["observed"]==o and r["feasible"]==f and r["infeasible"]==o-f
        assert r["observed_fraction_feasible"]==(str(F(f,o)) if o else None)
    boundary=app({"value":"1/4097","max_denominator":4096})
    assert (boundary["lower"],boundary["upper"])==("0","1/4096")
    # Disconfirm naive nearest integer for the exact tiny residual fixture.
    wrong=round(float(F("1000000000000000000000000000000.25")))
    assert F(wrong)!=F("1000000000000000000000000000000.25")
    return {"approximation_cases":124,"farey_adjacency_checks":brackets,"minimal_denominator_checks":checks,"sparse_masks":64,"float_loss_cases":naive,"wrong_integer_rejected":True,"boundary":boundary,"mismatches":0,
        "source_sha256":{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("approx.py","tolerance.py","sparse.py")}}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
