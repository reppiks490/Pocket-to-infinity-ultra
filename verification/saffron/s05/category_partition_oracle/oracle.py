"""Independent pairwise intersection length reference and exhaustive display control."""
from fractions import Fraction as F
from itertools import product
import random,json,hashlib
from pathlib import Path
from category_partition import evaluate
from category_length_display import evaluate as display
from sparse_category_partition import sparse
def enc(a):return [{"start":str(x),"end":str(y),"label":k} for x,y,k in a]
def widths(a,b,lo,hi):
    joint=match=F(0)
    al=sum((y-x for x,y,k in a if k is not None),F(0));bl=sum((y-x for x,y,k in b if k is not None),F(0))
    for x,y,k in a:
        if k is None:continue
        for u,v,l in b:
            if l is None:continue
            z=max(F(0),min(y,v)-max(x,u));joint+=z
            if k==l:match+=z
    return [match,joint-match,al-joint,bl-joint,hi-lo-al-bl+joint],match/joint if joint else None
def check(a,b,lo,hi,r):
    w,f=widths(a,b,lo,hi)
    assert [F(x["length"]) for x in r["categories"]]==w
    assert (F(r["match_fraction_given_joint"]) if r["match_fraction_given_joint"] is not None else None)==f
    assert sum(w)==hi-lo
    return 7,int(w[-1]>0)
def main():
    rng=random.Random(7605);cases=checks=naive=loss=displays=0;enumerated=0
    for i in range(250):
        def gen():
            pts=sorted(rng.sample(range(-12,14),2*rng.randint(0,10)))
            return [(F(x,3),F(y,3),rng.choice("abc")) for x,y in zip(pts[::2],pts[1::2])]
        a,b=gen(),gen();lo,hi=F(-4),F(5)
        for u,v in ((a,b),(b,a)):
            r=evaluate(dict(domain=[str(lo),str(hi)],left=enc(u),right=enc(v)));c,n=check(u,v,lo,hi,r);cases+=1;checks+=c;naive+=n
    for mask in range(64):
        a=[(F(i),F(i+1),"a" if mask>>i&1 else None) for i in range(6)];b=[(F(0),F(6),"a")]
        r=sparse(dict(domain=["0","6"],left=enc(a),right=enc(b),places=2,mode="half_even"));c,n=check(a,b,F(0),F(6),r);cases+=1;checks+=c;naive+=n
        assert F(r["state_lengths"]["left"]["null"])==6-mask.bit_count();assert F(r["state_lengths"]["left"]["observed"])==mask.bit_count();checks+=2
    for i in range(60):
        y=100000000000+i;raw={"domain":[str(y),str(y+1)],"left":[{"start":str(y),"end":f"{y}.000000000001","label":"a"}],"right":[]}
        r=evaluate(raw)
        assert r["categories"][2]["length"]=="1/1000000000000";loss+=int(float(raw["left"][0]["end"])==float(y));cases+=1;checks+=1
    for vals in product(range(4),repeat=4):
        for mode in ("half_even","half_up"):
            q=[F(v,3) for v in vals];total=sum(q);t=int(total);rem=total-t
            t+=int(rem>F(1,2) or rem==F(1,2) and (mode=="half_up" or t%2))
            r=display(dict(categories=[{"id":chr(97+i),"length":str(v)} for i,v in enumerate(q)],places=0,mode=mode))
            got=tuple(int(x["display"]) for x in r["categories"])
            cand=[p for p in product(*[range(int(v),int(v)+1+int(v.denominator!=1)) for v in q]) if sum(p)==t]
            enumerated+=len(cand);expected=min(cand,key=lambda p:(sum(abs(x-y) for x,y in zip(p,q)),tuple(-x for x in p)))
            assert got==expected;displays+=1
    assert loss==60 and naive>0
    return dict(cases=cases,exact_checks=checks,display_cases=displays,feasible_allocations=enumerated,naive_unknown_match_disagreements=naive,naive_float_collapse=loss,mismatches=0,sparse_masks=64,source_sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("category_partition.py","category_length_display.py","sparse_category_partition.py")},scope="Independent pairwise analytic and exhaustive small display reference; abstract intervals only")
if __name__=="__main__":print(json.dumps(main(),sort_keys=True,indent=2))
