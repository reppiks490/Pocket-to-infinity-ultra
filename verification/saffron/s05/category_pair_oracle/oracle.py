"""Independent exhaustive pair enumeration on small synthetic category counts."""
import itertools,json
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from category_pairs import evaluate
from pair_display import evaluate as display
from sparse_pairs import sparse
def main():
    cases=pair_checks=ratio_checks=display_checks=wrong=0
    def frac(a,b):return str(F(a,b)) if b else None
    for counts in itertools.product(range(5),repeat=4):
        cats=[dict(id=f'C{i}',count=k) for i,k in enumerate(counts)]
        ids=[(i,j) for i,k in enumerate(counts) for j in range(k)]
        with_pairs=list(itertools.product(ids,repeat=2));without=[(a,b) for a,b in with_pairs if a!=b]
        w=sum(a[0]==b[0] for a,b in with_pairs);wo=sum(a[0]==b[0] for a,b in without)
        r=evaluate(dict(categories=cats))
        assert r['same_with_replacement']==frac(w,len(with_pairs))
        assert r['different_with_replacement']==frac(len(with_pairs)-w,len(with_pairs))
        assert r['same_without_replacement']==frac(wo,len(without))
        assert r['different_without_replacement']==frac(len(without)-wo,len(without))
        assert r['effective_categories']==frac(len(with_pairs),w)
        ratio_checks+=5;pair_checks+=len(with_pairs)+len(without)
        for i,x in enumerate(r['rows']):
            assert x['share']==frac(sum(a[0]==i for a in ids),len(ids))
            assert x['same_with']==frac(sum(a[0]==b[0]==i for a,b in with_pairs),len(with_pairs))
            assert x['same_without']==frac(sum(a[0]==b[0]==i for a,b in without),len(without));ratio_checks+=3
        if without and r['same_with_replacement']!=r['same_without_replacement']:wrong+=1
        with localcontext() as ctx:
            ctx.prec=100
            for p in (0,2,12,40):
                for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                    z=display(dict(categories=cats,places=p,mode=mode))
                    for k,v in z['percentage_display'].items():
                        a=r[k]
                        if a is None:assert v is None
                        else:
                            f=F(a);exp=(Decimal(f.numerator)*100/Decimal(f.denominator)).quantize(Decimal(1).scaleb(-p),rounding=rounding)
                            assert Decimal(v)==exp
                        display_checks+=1
        cases+=1
    masks=0
    for mask in range(256):
        cats=[dict(id=f'C{i}',**({'count':i%3} if mask>>i&1 else {})) for i in range(8)]
        r=sparse(dict(categories=cats,places=2,mode='half_even'))
        assert r['observed']==mask.bit_count()
        assert (r['full_metrics'] is not None)==(mask==255)
        assert r['recorded_total']==(sum(i%3 for i in range(8) if mask>>i&1) if mask else None)
        masks+=1
    assert wrong>0
    return dict(cases=cases,enumerated_ordered_pairs=pair_checks,exact_proportion_fields=ratio_checks,display_checks=display_checks,wrong_replacement_denominator_controls=wrong,sparse_masks=masks,mismatches=0,scope='Independent finite enumeration of abstract supplied synthetic counts, no population inference, individual classification, physical or financial interpretation.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
