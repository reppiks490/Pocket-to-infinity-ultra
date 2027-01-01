"""Independent discrete exhaustive mass placements, sparse directions and decimal checks."""
import json,random,hashlib
from itertools import product
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_FLOOR,ROUND_CEILING
from pathlib import Path
from rebin_bounds import evaluate
from rebin_display import display
from sparse_rebin import sparse
def partitions(n,k):
    if k==1:yield (n,);return
    for i in range(n+1):
        for tail in partitions(n-i,k-1):yield (i,)+tail
def possible(a,b):
    grid=sorted(set(a+b));out=[set() for _ in a[:-1]]
    for x,y in zip(grid,grid[1:]):
        q=(x+y)/2;i=next(i for i,(u,v) in enumerate(zip(a,a[1:])) if u<=q<v);j=next(i for i,(u,v) in enumerate(zip(b,b[1:])) if u<=q<v);out[i].add(j)
    return [sorted(s) for s in out]
def enum(a,b,m):
    choices=[]
    for n,js in zip(m,possible(a,b)):
        rows=[]
        for p in partitions(n,len(js)):
            row=[0]*(len(b)-1)
            for j,v in zip(js,p):row[j]=v
            rows.append(row)
        choices.append(rows)
    out=[tuple(map(sum,zip(*p))) for p in product(*choices)]
    return out,[(min(v),max(v)) for v in zip(*out)]
def d(a,b,m):return dict(source_edges=list(map(str,a)),target_edges=list(map(str,b)),mass=list(map(str,m)))
def main():
    rng=random.Random(7805);cases=checks=decimal=placements=jointcounter=uniformcounter=0
    for i in range(180):
        a=[F(0)]+[F(x) for x in sorted(rng.sample(range(1,8),rng.randrange(0,4)))]+[F(8)]
        b=[F(0)]+[F(x) for x in sorted(rng.sample(range(1,8),rng.randrange(0,4)))]+[F(8)]
        m=[rng.randrange(0,4) for _ in a[:-1]];res,bounds=enum(a,b,m);placements+=len(res)
        r=evaluate(d(a,b,m));assert [(F(x["lower"]),F(x["upper"])) for x in r["target_bins"]]==bounds;checks+=2*len(bounds)
        upper=tuple(v[1] for v in bounds);jointcounter+=int(upper not in res)
        uniformcounter+=sum(lo!=hi for lo,hi in bounds)
        rr=display({**d(a,b,[F(x,3) for x in m]),"places":i%7,"mode":"half_even"})
        with localcontext() as ctx:
            ctx.prec=80;q=Decimal(1).scaleb(-(i%7))
            for (lo,hi),x in zip(bounds,rr["target_bins"]):
                a0,b0=Decimal(lo)/3,Decimal(hi)/3
                assert Decimal(x["display"]["outward_lower"])==a0.quantize(q,rounding=ROUND_FLOOR);assert Decimal(x["display"]["outward_upper"])==b0.quantize(q,rounding=ROUND_CEILING);decimal+=2
        cases+=1
    for mask in range(64):
        a=list(map(F,range(7)));b=[F(0),F(2),F(5),F(6)];m=[1 if mask>>i&1 else None for i in range(6)]
        r=sparse(dict(source_edges=list(map(str,a)),target_edges=list(map(str,b)),mass=[{"value":"1"} if v is not None else {} for v in m],places=2,mode="half_even"))
        ranges=[enum(a,b,[v if v is not None else fill for v in m])[1] for fill in (0,1,2)]
        for j,x in enumerate(r["target_bins"]):
            l,h=ranges[0][j];assert F(x["lower"])==l and F(x["known_upper"])==h
            if ranges[2][j][1]>ranges[1][j][1]>h:assert x["upper_status"]=="unbounded" and x["upper"] is None
            else:assert x["upper_status"]=="finite" and F(x["upper"])==h
            checks+=4
        cases+=1
    loss=0
    for i in range(60):
        y=100000000000+i;raw=dict(source_edges=[str(y),f"{y}.000000000001",str(y+1)],target_edges=[str(y),f"{y}.000000000001",str(y+1)],mass=["1","0"])
        r=evaluate(raw);assert r["target_bins"][0]["exact"]=="1";loss+=int(float(raw["source_edges"][0])==float(raw["source_edges"][1]));checks+=1;cases+=1
    assert loss==60 and jointcounter>0
    return dict(cases=cases,placements=placements,exact_checks=checks,decimal_checks=decimal,sparse_masks=64,nonjoint_upper_vectors=jointcounter,nonidentifiable_target_bins=uniformcounter,naive_float_collapse=loss,mismatches=0,source_sha256={n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in ("rebin_bounds.py","rebin_display.py","sparse_rebin.py")},scope="Independent finite integer placement oracle and sparse unbounded direction controls on abstract bins only")
if __name__=="__main__":print(json.dumps(main(),sort_keys=True,indent=2))
