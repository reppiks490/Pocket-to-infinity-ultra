"""Independent descriptive midrank count oracle and raw pair-difference identity."""
import json,random,itertools
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from rank_agreement import evaluate
from sparse_rank_agreement import sparse
from rank_agreement_display import root_display
def oracle(a):
    n=len(a)
    def mid(vals):return [F(1)+sum(z<v for z in vals)+F(sum(z==v for z in vals)-1,2) for v in vals]
    x=mid([v[0] for v in a]);y=mid([v[1] for v in a])
    c=xx=yy=None
    if n:
        pairs=list(itertools.combinations(range(n),2))
        c=sum(((x[i]-x[j])*(y[i]-y[j]) for i,j in pairs),F(0))/n
        xx=sum(((x[i]-x[j])**2 for i,j in pairs),F(0))/n
        yy=sum(((y[i]-y[j])**2 for i,j in pairs),F(0))/n
    sq=c*c/(xx*yy) if xx and yy else None
    sig=None if sq is None else (1 if c>0 else -1 if c<0 else 0)
    return x,y,c,xx,yy,sig,sq
def compare(a,r):
    x,y,c,xx,yy,sign,sq=oracle(a);fmt=lambda x:str(x) if x is not None else None
    assert [v['rank_x'] for v in r['rows']]==list(map(str,x))
    assert [v['rank_y'] for v in r['rows']]==list(map(str,y))
    assert [r[k] for k in ('cross','sum_x_square','sum_y_square','sign','squared_agreement')]==[fmt(c),fmt(xx),fmt(yy),sign,fmt(sq)]
    return len(a)*2+5
def main():
    rng=random.Random(1948);full=sparse_fields=0;naive=0;cases=180
    for z in range(cases):
        n=1+z%64;a=[(F(rng.randrange(-5,6),rng.randrange(1,4)),F(rng.randrange(-5,6),rng.randrange(1,4))) for _ in range(n)]
        b=evaluate(dict(pairs=[list(map(str,x)) for x in a]));full+=compare(a,b)
        m=[rng.randrange(4) for _ in a];d=[{**({'x':str(x)} if mode in (0,1) else {}),**({'y':str(y)} if mode in (0,2) else {})} for (x,y),mode in zip(a,m)]
        sr=sparse(dict(pairs=d,places=3,mode='half_even'));sub=[v for v,mode in zip(a,m) if mode==0];sparse_fields+=compare(sub,sr)
        assert sr['complete_pairs']==len(sub) and sr['coverage']==str(F(len(sub),n));assert [r['source_index'] for r in sr['rows']]==[i for i,mode in enumerate(m) if mode==0]
        if b['status']=='defined':
            x,y,*_=oracle(a);d2=sum(((i-j)**2 for i,j in zip(x,y)),F(0));wrong=1-6*d2/(n*(n*n-1));true_sign=b['sign'];sq=F(b['squared_agreement'])
            if wrong*wrong!=sq or (1 if wrong>0 else -1 if wrong<0 else 0)!=true_sign:naive+=1
    float_loss=0
    for i in range(60):
        a=F(999999999999-i);b=a-F(1,10**12);d=[[str(a),'2'],[str(b.numerator)+'/'+str(b.denominator),'1']]
        # Use bounded decimal input rather than oversized rational numerator.
        d[1][0]=f'{999999999998-i}.999999999999'
        assert evaluate({'pairs':d})['sign']==1
        if float(d[0][0])==float(d[1][0]):float_loss+=1
    assert float_loss==60
    decimal=0
    with localcontext() as ctx:
        ctx.prec=100
        for a in range(1,26):
            for den in (25,27,31,49):
                for sign in (-1,1):
                    for p in (0,2,18):
                        for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                            expected=((Decimal(a)/Decimal(den)).sqrt()*sign).quantize(Decimal(1).scaleb(-p),rounding=rounding)
                            assert Decimal(root_display(str(F(a,den)),sign,p,mode)['nearest'])==expected;decimal+=1
    return dict(full_cases=cases,sparse_cases=cases,full_fields=full,sparse_fields=sparse_fields,naive_no_ties_formula_errors=naive,float_order_collapses=float_loss,decimal_checks=decimal,mismatches=0,scope='Independent exact descriptive rank-count and difference identities; no inference, p-values, fitting, prediction or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
