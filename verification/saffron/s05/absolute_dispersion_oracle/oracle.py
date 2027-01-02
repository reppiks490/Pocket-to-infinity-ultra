"""Independent order-count selection, exact arithmetic and decimal controls."""
import json,itertools,random
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from dispersion_display import evaluate,METRICS
from sparse_dispersion import sparse
def median(xs):
    def select(k):
        return next(x for x in xs if sum(y<x for y in xs)<=k<sum(y<=x for y in xs))
    n=len(xs);return (select((n-1)//2)+select(n//2))/2
def reference(xs):
    mu=sum(xs,F(0))/len(xs);md=median(xs);a=[abs(x-mu) for x in xs];b=[abs(x-md) for x in xs]
    return [mu,md,sum(a,F(0))/len(xs),sum(b,F(0))/len(xs),median(b),max(xs)-min(xs)]
def main():
    rng=random.Random(91);pool=['-2','-1/3','0','1/3','2']
    cases=[list(x) for x in itertools.product(pool,repeat=4)]
    cases += [[f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}' for _ in range(1+i%16)] for i in range(120)]
    cases += [[f'999999999999.{j:012d}' for j in range(i,i+3)] for i in range(60)]
    checks=decimals=losses=0
    for i,x in enumerate(cases):
        vals=list(map(F,x));expected=reference(vals);p=i%41;m='half_even' if i%2 else 'half_up'
        r=evaluate(dict(values=x,places=p,mode=m))
        assert [F(r[k]) for k in METRICS]==expected;checks+=6
        with localcontext() as ctx:
            ctx.prec=320
            mode=ROUND_HALF_EVEN if m=='half_even' else ROUND_HALF_UP
            def q(v):return (Decimal(v.numerator)/Decimal(v.denominator)).quantize(Decimal(1).scaleb(-p),rounding=mode)
            for k,v in zip(METRICS,expected):assert Decimal(r['display'][k])==q(v);decimals+=1
            rounded=[F(q(v)) for v in vals];cf=reference(rounded)
            assert [F(r['counterfactual_round_first'][k]) for k in METRICS]==cf
            assert [F(r['counterfactual_delta'][k]) for k in METRICS]==[a-b for a,b in zip(cf,expected)];checks+=12
        for row,v in zip(r['rows'],vals):
            assert [F(row[k]) for k in ('value','absolute_from_mean','absolute_from_median')]==[v,abs(v-expected[0]),abs(v-expected[1])];checks+=3
        if expected[4]>0 and len(set(map(float,vals)))==1:losses+=1
    masks=0
    for mask in range(256):
        r=sparse(dict(values=[{'value':str(i%3)} if mask>>i&1 else {} for i in range(8)],places=2,mode='half_even'))
        assert r['observed']==mask.bit_count() and (r['full_metrics'] is not None)==(mask==255)
        if mask:assert [x['original_index'] for x in r['observed_subset']['rows']]==[i for i in range(8) if mask>>i&1]
        else:assert r['observed_subset'] is None
        masks+=1
    assert losses==60
    return dict(vectors=len(cases),exact_fields=checks,decimal_checks=decimals,float_collapse_controls=losses,sparse_masks=masks,mismatches=0,scope='Independent rank-count selection and exact abstract rational descriptive comparison only, not anomaly classification, inference, financial or physical interpretation.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
