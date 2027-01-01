"""Independent finite grid oracle for abstract marginal rank and tie bounds."""
import itertools,json,random,sys
from fractions import Fraction as F
from rank_bounds import calculate
from rank_display import display
from sparse_rank import sparse
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
def oracle(boxes):
    # All global endpoints and a representative in every open interval.
    endpoints=sorted(set(itertools.chain.from_iterable(boxes)))
    grid=sorted(set(endpoints+[(a+b)/2 for a,b in zip(endpoints,endpoints[1:])]))
    choices=[[x for x in grid if a<=x<=b] for a,b in boxes]
    n=len(boxes); minimum=[n]*n;maximum=[1]*n
    can=[set() for _ in boxes];must=[set(range(n))-{i} for i in range(n)]
    count=0
    for vals in itertools.product(*choices):
        count+=1
        # Sorting distinct values and indexing first position, not endpoint formula.
        ordered=sorted(vals)
        for i,x in enumerate(vals):
            rank=ordered.index(x)+1
            minimum[i]=min(minimum[i],rank);maximum[i]=max(maximum[i],rank)
            ties={j for j,y in enumerate(vals) if i!=j and x==y}
            can[i]|=ties;must[i]&=ties
    return [(minimum[i],maximum[i],len(can[i]),len(must[i])) for i in range(n)],count
def main():
    rng=random.Random(7218)
    cases=[];assignments=checks=naive=high=0
    fixed=[(F(0),F(0)),(F(0),F(1)),(F(1),F(2)),(F(2),F(2)),(F(1,3),F(2,3))]
    suites=list(itertools.product(fixed,repeat=3))
    for _ in range(120):
        vals=[sorted((F(rng.randrange(-12,13),rng.randrange(1,5)),F(rng.randrange(-12,13),rng.randrange(1,5)))) for i in range(4)]
        suites.append(vals)
    for i in range(60):
        v=F(10**25+i);suites.append([(v,v),(v+F(1,3),v+F(2,3)),(v+1,v+1)]);high+=1
    for ci,boxes in enumerate(suites):
        n=len(boxes);items={str(i):[str(a),str(b)] for i,(a,b) in enumerate(boxes)}
        want,count=oracle(boxes);assignments+=count
        got=calculate({"items":items})["items"]
        mids=[(a+b)/2 for a,b in boxes]
        mr=[sorted(mids).index(m)+1 for m in mids]
        for i,(lo,hi,can,must) in enumerate(want):
            v=got[str(i)]
            assert (v["rank_min"],v["rank_max"],v["possible_ties"],v["certain_ties"])==(lo,hi,can,must),(ci,i,v,want)
            checks+=4
            naive+=int((mr[i],mr[i])!=(lo,hi))
        cases.append({"id":ci,"boxes":items,"expected":want,"assignments":count})
    # Sparse 6-item mask; no imputation, exact subset and full gate.
    allboxes=[(F(i),F(i+1)) for i in range(6)]; sparse_checks=0
    for mask in range(64):
        ids=[str(i) for i in range(6)];v={k:[str(a),str(b)] for i,(k,(a,b)) in enumerate(zip(ids,allboxes)) if mask>>i&1}
        r=sparse({"declared":ids,"items":v,"places":3,"mode":"half_even"})
        assert r["observed_count"]==mask.bit_count() and r["complete"]==(mask==63)
        for row in r["rows"]:
            assert (row["observed_subset"] is not None)==(row["id"] in v)
            assert (row["full_declared"] is not None)==(mask==63)
        sparse_checks+=14
    # Decimal nearest independent direct division.
    decimal_checks=0
    with localcontext() as c:
        c.prec=100
        for n in (2,3,4,8,11,16,32,64):
            items={str(i):[str(i)]*2 for i in range(n)}
            for p in (0,2,8,32):
                for m,rm in (("half_even",ROUND_HALF_EVEN),("half_up",ROUND_HALF_UP)):
                    v=display({"items":items,"places":p,"mode":m})["items"]
                    for i in range(n):
                        expected=format((Decimal(i)/Decimal(n-1)).quantize(Decimal(1).scaleb(-p),rounding=rm),f".{p}f")
                        assert v[str(i)]["strict_lower_fraction"]["certified_nearest"]==expected
                        decimal_checks+=1
    # Disconfirm singleton midpoint substitution for overlapping intervals.
    bad=[(F(0),F(2)),(F(1),F(1))]
    expected,_=oracle(bad);assert expected[0][:2]!=(1,1)
    result={"cases":len(cases),"finite_grid_assignments":assignments,"rank_tie_checks":checks,"naive_midpoint_disagreements":naive,"high_offset_cases":high,"sparse_masks":64,"sparse_checks":sparse_checks,"decimal_checks":decimal_checks,"mismatches":0,"deliberately_wrong_midpoint_rejected":True,"sample_case_ids":[0,124,125,len(cases)-1],"limitations":"Marginal extrema and pair tie existence only; finite representative grids for bounded synthetic rational cases. No joint ordering, probability or consequential application."}
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=="__main__":main()
