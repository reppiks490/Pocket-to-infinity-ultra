"""Independent augmented matrix powers and seed-completion controls."""
import random,json
from fractions import Fraction as F
from recurrence import evaluate
from sparse_recurrence import sparse
from recurrence_display import units
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP

def matvec(A,x):return [sum((a*b for a,b in zip(row,x)),F(0)) for row in A]
def oracle(c,s,b,n):
    k=len(c);A=[[F(0)]*(k+1) for _ in range(k+1)]
    A[0]=c+[b]
    for j in range(1,k):A[j][j-1]=F(1)
    A[-1][-1]=F(1)
    x=s[::-1]+[F(1)];out=s[:]
    for _ in range(k,n):x=matvec(A,x);out.append(x[0])
    return out
def fixture(c,s,b,n):
    return dict(coefficients=list(map(str,c)),seeds=list(map(str,s)),bias=str(b),terms=n)
def main():
    rng=random.Random(1848);cases=checks=sparse_cases=sparse_checks=completion_cases=naive=0
    for _ in range(180):
        k=rng.randrange(1,9);n=rng.randrange(k,33);c=[F(rng.randrange(-4,5),rng.randrange(1,6)) for _ in range(k)];s=[F(rng.randrange(-5,6),rng.randrange(1,6)) for _ in range(k)];b=F(rng.randrange(-4,5),rng.randrange(1,6))
        r=evaluate(fixture(c,s,b,n));v=oracle(c,s,b,n);assert r['values']==list(map(str,v));checks+=n;cases+=1
        # Independently derive unknown weight by unit completion differences.
        mask=[rng.randrange(2) for _ in s];d=fixture(c,s,b,n);d.update(seeds=[{} if m else {'value':str(x)} for x,m in zip(s,mask)],places=3,mode='half_even')
        sr=sparse(d);base=[F(0) if m else x for x,m in zip(s,mask)];baseline=oracle(c,base,b,n);weights=[]
        for j,m in enumerate(mask):
            se=base[:]
            if m:se[j]=F(1)
            weights.append([a-z for a,z in zip(oracle(c,se,b,n),baseline)])
        for i,form in enumerate(sr['forms']):
            w=[x[i] for x in weights];expected=str(baseline[i]) if not any(w) else None
            assert form==dict(constant=str(baseline[i]),unknown_weights=list(map(str,w)),exact=expected)
            sparse_checks+=k+2
            if any(mask) and i>=k and expected is not None:naive+=1
        for _ in range(2):
            seeds=[F(rng.randrange(-5,6),3) if m else x for x,m in zip(s,mask)]
            actual=oracle(c,seeds,b,n)
            for i,form in enumerate(sr['forms']):
                reconstructed=F(form['constant'])+sum((F(w)*x for w,x in zip(form['unknown_weights'],seeds)),F(0))
                assert reconstructed==actual[i]
            completion_cases+=1
        sparse_cases+=1
    # Cancellation control with a known exact nonzero value lost by float.
    float_loss=0
    for i in range(60):
        z=F(999999999999-i);b=F(1,999999999999)
        actual=oracle([F(1),F(-1)],[z,z],b,3)[-1]
        assert evaluate(fixture([F(1),F(-1)],[z,z],b,3))['values'][-1]==str(actual)
        if (float(z)+float(b))-float(z)==0 and actual!=0:float_loss+=1
    assert float_loss==60
    # Deliberately wrong blanket unknown assumption.
    d=dict(coefficients=['1','-1'],seeds=[{}, {'value':'0'}],bias='0',terms=5,places=2,mode='half_even')
    assert sparse(d)['values'][-1]=='0';naive+=1
    decimal=0
    with localcontext() as ctx:
        ctx.prec=90
        for a in range(-25,25):
            for den in (2,3,7,25):
                for p in (0,2,18):
                    for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                        assert units(F(a,den),p,mode)==int((Decimal(a)*Decimal(10)**p/Decimal(den)).quantize(Decimal(1),rounding=rounding));decimal+=1
    return dict(matrix_cases=cases,exact_terms=checks,sparse_cases=sparse_cases,symbolic_fields=sparse_checks,completion_controls=completion_cases,naive_blanket_unknown_errors=naive,float_cancellation_errors=float_loss,decimal_checks=decimal,mismatches=0,scope='Seeded finite formal arithmetic independent augmented matrix and unit completion controls; no data fitting, forecast, native host, browser or deployment.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
