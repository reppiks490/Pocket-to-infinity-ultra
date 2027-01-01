"""Independent direct selection enumeration and missing-denominator controls."""
import json,random
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from table_window import evaluate
from sparse_table_window import sparse
from table_window_display import units
def main():
    rng=random.Random(1918);full_checks=sparse_checks=naive=windows=0
    for z in range(180):
        h,w=rng.randrange(1,17),rng.randrange(1,17)
        a=[[F(rng.randrange(-9,10),rng.randrange(1,9)) for j in range(w)] for i in range(h)]
        q=[]
        for _ in range(1+z%32):
            i,j=rng.randrange(h),rng.randrange(w);q.append([i,j,rng.randrange(i+1,h+1),rng.randrange(j+1,w+1)])
        r=evaluate(dict(table=[[str(x) for x in row] for row in a],windows=q))
        states=[[rng.randrange(5) for j in range(w)] for i in range(h)]
        schema=[[[{}, {'value':None},{'value':' '},{'value':False},{'value':str(a[i][j])}][states[i][j]] for j in range(w)] for i in range(h)]
        sr=sparse(dict(table=schema,windows=q,places=3,mode='half_even'))
        for order,(i,j,k,l) in enumerate(q):
            allv=[a[u][v] for u in range(h) for v in range(w) if i<=u<k and j<=v<l];n=len(allv)
            x=r['windows'][order];t=sum(allv,F(0));assert (x['cells'],x['total'],x['mean'])==(n,str(t),str(t/n));full_checks+=3
            s=[(states[u][v],a[u][v]) for u in range(h) for v in range(w) if i<=u<k and j<=v<l]
            known=[v for state,v in s if state==4];m=len(known);ts=sum(known,F(0));counts={key:sum(state==idx for state,v in s) for idx,key in enumerate(('absent','null','blank','invalid','observed'))}
            x=sr['windows'][order]
            expect=(counts,m,str(F(m,n)),str(ts) if m else None,str(ts/m) if m else None,str(ts) if m==n else None,str(ts/n) if m==n else None,m==n)
            got=tuple(x[key] for key in ('counts','observed_cells','coverage','known_total','known_mean','total','mean','complete'));assert got==expect;sparse_checks+=12
            if m==0 or m!=n and ts/m!=ts/n:naive+=1
            windows+=1
    cancellations=0
    for i in range(60):
        z=F(999999999999-i);small=F(1,999999999999);a=[[str(z),str(small),str(-z)]]
        assert evaluate(dict(table=a,windows=[[0,0,1,3]]))['windows'][0]['total']==str(small)
        if (float(z)+float(small))+float(-z)==0:cancellations+=1
    assert cancellations==60
    # Full prefix window and split by row/column gives identical exact totals.
    d=dict(table=[['1/3']*16 for _ in range(16)],windows=[[0,0,16,16],[0,0,8,16],[8,0,16,16]])
    x=evaluate(d)['windows'];assert F(x[0]['total'])==F(x[1]['total'])+F(x[2]['total'])
    decimal=0
    with localcontext() as ctx:
        ctx.prec=90
        for a in range(-25,25):
            for den in (2,3,7,25):
                for p in (0,2,18):
                    for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                        assert units(F(a,den),p,mode)==int((Decimal(a)*Decimal(10)**p/Decimal(den)).quantize(Decimal(1),rounding=rounding));decimal+=1
    return dict(seed_tables=180,windows=windows,full_fields=full_checks,sparse_fields=sparse_checks,naive_denominator_or_empty_errors=naive,float_cancellation_errors=cancellations,decimal_checks=decimal,split_control=True,mismatches=0,scope='Independent selection enumeration on abstract numeric tables; no physical, geographic, time, predictive, installed or deployed claim.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
