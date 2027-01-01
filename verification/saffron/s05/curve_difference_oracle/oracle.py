"""Independent merged-breakpoint analytic reference; abstract synthetic data."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
import random,json,hashlib
from pathlib import Path
from curve_difference import evaluate
from difference_display import display
from sparse_difference import sparse
def interp(a,b,x):
    return (a[1]*(b[0]-x)+b[1]*(x-a[0]))/(b[0]-a[0])
def reference(a,b):
    lo=max(a[0][0],b[0][0]);hi=min(a[-1][0],b[-1][0])
    if hi<=lo:return [],F(0),None,None
    grid=sorted({lo,hi}|{x for x,y in a+b if lo<x<hi})
    out=[];length=F(0);sa=aa=F(0)
    def find(nodes,mid):
        return next(((u,v) for u,v in zip(nodes,nodes[1:]) if u[0]<mid<v[0] and u[1] is not None and v[1] is not None),None)
    for x,z in zip(grid,grid[1:]):
        m=(x+z)/2;u,v=find(a,m),find(b,m)
        if not u or not v:continue
        p=interp(*u,x)-interp(*v,x);q=interp(*u,z)-interp(*v,z);w=z-x
        s=w*(p+q)/2
        t=w*(p*p+q*q)/(2*(abs(p)+abs(q))) if p*q<0 else w*(abs(p)+abs(q))/2
        root=x-w*p/(q-p) if p*q<0 else None
        out.append([x,z,p,q,s,t,root]);length+=w;sa+=s;aa+=t
    return out,length,sa if out else None,aa if out else None
def checked(a,b,r):
    rows,w,s,t=reference(a,b)
    keys=("start","end","difference_start","difference_end","signed_area","absolute_area","interior_crossing")
    assert [[F(x[k]) if x[k] is not None else None for k in keys] for x in r["segments"]]==rows
    assert F(r["compared_length"])==w
    for k,v in (("signed_area",s),("absolute_area",t),("mean_absolute_difference",t/w if w else None)):
        assert (F(r[k]) if r[k] is not None else None)==v
    return len(rows)*7+4, int(s is not None and abs(s)!=t)
def enc(a):return [[str(x),str(y)] for x,y in a]
def sp(a):return [{"x":str(x),"y":str(y) if y is not None else None} for x,y in a]
def main():
    rng=random.Random(7505);cases=checks=wrong=rounds=floatlost=0
    for i in range(180):
        a=[(F(x),F(rng.randrange(-20,21),rng.randrange(1,9))) for x in sorted(rng.sample(range(-12,20),rng.randint(2,12)))]
        b=[(F(x),F(rng.randrange(-20,21),rng.randrange(1,9))) for x in sorted(rng.sample(range(-12,20),rng.randint(2,12)))]
        for u,v in [(a,b),(b,a)]:
            d={"left":enc(u),"right":enc(v)};r=evaluate(d);c,n=checked(u,v,r);cases+=1;checks+=c;wrong+=n
            p=i%7;mode="half_even" if i%2 else "half_up"
            ds=display({**d,"places":p,"mode":mode})
            with localcontext() as ctx:
                ctx.prec=150;quant=Decimal(1).scaleb(-p)
                for k,v in ds["metrics"].items():
                    if v is None:continue
                    z=F(r[k]);q=(Decimal(z.numerator)/Decimal(z.denominator)).quantize(quant,rounding=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP)
                    assert Decimal(v["display"])==q
                    assert F(v["display"])-z==F(v["display_minus_exact"]);rounds+=2
    for i in range(60):
        # Decimal literals stay within the source's 12+12 digit bounds.
        y=100000000000+i
        raw={"left":[["0",f"{y}.000000000001"],["1",f"{y}.000000000003"]],"right":[["0",str(y)],["1",str(y)]]}
        a=[tuple(map(F,z)) for z in raw["left"]];b=[tuple(map(F,z)) for z in raw["right"]]
        r=evaluate(raw);c,n=checked(a,b,r);checks+=c;cases+=1;wrong+=n
        floatlost+=int(float(raw["left"][0][1])==float(y) and F(r["absolute_area"])>0)
    for mask in range(64):
        a=[(F(i),F(i-2) if mask>>i&1 else None) for i in range(6)]
        b=[(F(0),F(1)),(F(5),F(1))]
        r=sparse({"left":sp(a),"right":sp(b),"places":3,"mode":"half_even"})
        c,n=checked(a,b,r["known_comparison"]);checks+=c;wrong+=n;cases+=1
        w=reference(a,b)[1];assert F(r["known_compared_length"])==w and F(r["uncovered_common_length"])==5-w and r["complete_interval"]==(w==5);checks+=3
    a=[(F(2*i),F(1)) for i in range(32)];b=[(F(2*i+1),F(0)) for i in range(32)]
    r=evaluate({"left":enc(a),"right":enc(b)});c,n=checked(a,b,r);checks+=c;cases+=1;wrong+=n
    assert len(r["segments"])==61 and r["absolute_area"]=="61"
    for d,kind,point in [({"left":[["0","0"],["1","1"]],"right":[["1","0"],["2","0"]]},"point_only",{"x":"1","difference":"1"}),({"left":[["0","0"],["1","1"]],"right":[["2","0"],["3","0"]]},"disjoint",None)]:
        r=evaluate(d);assert r["overlap_status"]==kind and r["point"]==point and r["absolute_area"] is None;checks+=3;cases+=1
    assert floatlost==60 and wrong>0
    return {"cases":cases,"exact_checks":checks,"decimal_checks":rounds,"max_segments":61,"sparse_masks":64,"naive_absolute_signed_counterexamples":wrong,"naive_float_collapse":floatlost,"mismatches":0,"source_sha256":{n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in ["curve_difference.py","difference_display.py","sparse_difference.py"]},"scope":"Independent merged-breakpoint reference, synthetic abstract curves, no physical or installed host evidence"}
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
