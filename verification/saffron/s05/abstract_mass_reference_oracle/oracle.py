"""Independent integer-mass reference oracle for abstract synthetic tables."""
import json,itertools,random,math
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from mass_reference import evaluate
from mass_display import display
from sparse_mass import sparse
def tab(v):
    return {"rows":[f"r{i}" for i in range(len(v))],"columns":[f"c{j}" for j in range(len(v[0]))],"values":[list(map(str,r)) for r in v]}
def main():
    rng=random.Random(741618);cases=[]
    for a,b,c,d in itertools.product(range(4),repeat=4):cases.append([[F(a),F(b)],[F(c),F(d)]])
    for _ in range(100):cases.append([[F(rng.randrange(30),rng.randrange(1,13)) for _ in range(4)] for _ in range(3)])
    for i in range(60):cases.append([[F(10**11+i),F(1,999999999989-i)],[F(0),F(1)]])
    cases.append([[F(1)]*8 for _ in range(8)])
    checks=naive=dec_checks=0
    for ci,v in enumerate(cases):
        d=tab(v);r=evaluate(d);n=len(v);m=len(v[0])
        den=math.lcm(*(x.denominator for row in v for x in row));a=[[int(x*den) for x in row] for row in v]
        flat=list(itertools.chain.from_iterable(a));total=sum(flat)
        assert F(r["total"])==F(total,den)
        assert r["reference_defined"]==bool(total)
        if not total:
            assert r["normalized_half_l1"] is None;continue
        # Independent product of normalized marginals, then de-normalize.
        l1=F(0);e=[]
        for i,j in itertools.product(range(n),range(m)):
            ri=F(sum(flat[i*m:(i+1)*m]),total);cj=F(sum(flat[j::m]),total)
            expected=ri*cj*F(total,den);actual=v[i][j];x=r["cells"][i*m+j]
            assert F(x["reference"])==expected and F(x["difference"])==actual-expected
            l1+=abs(actual-expected);e.append(expected);checks+=2
            naive+=int(expected!=F(total,den*n*m))
        for i in range(n):assert sum(e[i*m:(i+1)*m])==sum(v[i]);checks+=1
        for j in range(m):assert sum(e[j::m])==sum(row[j] for row in v);checks+=1
        assert F(r["normalized_half_l1"])==l1/(2*F(total,den));checks+=1
        # Transposition and scale preserve normalized discrepancy.
        tr=evaluate(tab(list(zip(*v))));sc=evaluate(tab([[x*2 for x in row] for row in v]))
        assert tr["normalized_half_l1"]==r["normalized_half_l1"]==sc["normalized_half_l1"];checks+=2
        if ci<356:
            p=ci%6;mode="half_even" if ci%2 else "half_up";rr=display(d|{"places":p,"mode":mode})
            with localcontext() as ctx:
                ctx.prec=120;rm=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP
                for x in rr["cells"]:
                    for k in ("mass","reference","difference"):
                        f=F(x[k]);z=(Decimal(f.numerator)/Decimal(f.denominator)).quantize(Decimal(1).scaleb(-p),rounding=rm)
                        assert F(x[k+"_display"]["display"])==F(z);dec_checks+=1
    masks=0
    rows=["a","b"];cols=["x","y","z"];v=[[F(0),F(1),F(2)],[F(3),F(0),F(1,2)]]
    for mask in range(64):
        values={r:{c:str(v[i][j]) for j,c in enumerate(cols) if mask>> (3*i+j)&1} for i,r in enumerate(rows)}
        rr=sparse({"rows":rows,"columns":cols,"values":values,"places":2,"mode":"half_even"})
        assert rr["observed"]==mask.bit_count()
        assert rr["reference_status"]==("defined" if mask==63 else "unavailable_incomplete")
        for i,r in enumerate(rr["row_coverage"]):
            assert r["observed"]==sum(mask>>(3*i+j)&1 for j in range(3))
        for j,c in enumerate(rr["column_coverage"]):
            assert c["observed"]==sum(mask>>(3*i+j)&1 for i in range(2))
        masks+=7
    test=evaluate(tab([[F(3),F(0)],[F(1),F(2)]]))
    assert F(test["cells"][0]["reference"])!=F(6,4)
    print(json.dumps({"cases":len(cases),"reference_checks":checks,"decimal_checks":dec_checks,"sparse_masks":64,"sparse_checks":masks,"naive_uniform_reference_disagreements":naive,"large_imbalance_cases":60,"wrong_uniform_control_rejected":True,"mismatches":0,"scope":"Abstract nonnegative mass, descriptive product-of-marginals reference only; no statistical inference or personal data."},sort_keys=True,indent=2))
if __name__=="__main__":main()
