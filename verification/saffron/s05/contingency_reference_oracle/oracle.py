"""Independent algebraic and high-precision decimal reference for abstract counts."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
import json,itertools,random
from contingency import evaluate
from contingency_display import evaluate as disp
from sparse_contingency import sparse
def main():
    cases=[[list(x[:2]),list(x[2:])] for x in itertools.product(range(4),repeat=4)]
    rng=random.Random(2318)
    for i in range(120):
        n=2+i%15;k=2+(i*7)%15
        cases.append([[rng.randrange(0,10**12) if i%2 else rng.randrange(0,20) for _ in range(k)] for _ in range(n)])
    cases.extend([[[0]*16 for _ in range(16)],[[999999999999]*16 for _ in range(16)],[[0,0,0],[1,2,3]],[[1,0],[0,1]]])
    exact_cells=display_cells=drift_cases=zero_margin_cases=0
    with localcontext() as ctx:
      ctx.prec=110
      for a in cases:
        n=len(a);k=len(a[0]);rs=[sum(row) for row in a];cs=[sum(row[j] for row in a) for j in range(k)];total=sum(rs)
        r=evaluate({'counts':a})
        assert r['total']==total and r['row_totals']==rs and r['column_totals']==cs
        if total:
            # Equivalent independent sum O^2/E - N, excluding zero margins.
            expected=total*sum((F(a[i][j]**2,rs[i]*cs[j]) for i in range(n) for j in range(k) if rs[i]*cs[j]),F(0))-total
            assert F(r['descriptive_chi_square'])==expected
            assert sum(F(c['expected']) for c in r['cells'])==total
            assert all(sum(F(c['expected']) for c in r['cells'] if c['row']==i)==rs[i] for i in range(n))
            assert all(sum(F(c['expected']) for c in r['cells'] if c['column']==j)==cs[j] for j in range(k))
            zeros=sum(rs[i]*cs[j]==0 for i in range(n) for j in range(k))
            assert r['zero_expected_cells']==zeros;zero_margin_cases+=zeros>0
        else:assert r['descriptive_chi_square'] is None and r['zero_expected_cells'] is None
        exact_cells+=n*k
        for p in (0,2,12,40):
          for name,mode in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
            z=disp({'counts':a,'places':p,'mode':name})
            if total:
                row=[F(0)]*n;col=[F(0)]*k
                for c in z['cells']:
                    i,j=c['row'],c['column'];e=F(rs[i]*cs[j],total)
                    v=(Decimal(rs[i]*cs[j])/Decimal(total)).quantize(Decimal(1).scaleb(-p),rounding=mode)
                    assert F(c['expected'])==e and F(c['display_expected'])==F(v) and F(c['display_error'])==F(v)-e
                    row[i]+=F(v);col[j]+=F(v);display_cells+=1
                assert z['display_row_errors']==[str(x-y) for x,y in zip(row,rs)] and z['display_column_errors']==[str(x-y) for x,y in zip(col,cs)]
                assert F(z['display_total_error'])==sum(row)-total
                drift_cases+=any(x!=y for x,y in zip(row,rs)) or any(x!=y for x,y in zip(col,cs))
            else:assert z['display_total'] is None and all(c['display_expected'] is None for c in z['cells'])
    masks=0
    for mask in range(64):
        raw=[[{'value':i*3+j} if mask>>(i*3+j)&1 else {} for j in range(3)] for i in range(2)]
        z=sparse({'cells':raw,'places':2,'mode':'half_even'});known=mask.bit_count()
        assert z['observed_cells']==known and z['coverage']==str(F(known,6))
        assert z['full_total']==(15 if known==6 else None)
        for i in range(2):assert z['row_margins'][i]['full_total']==(sum(range(3*i,3*i+3)) if mask>>(3*i)&7==7 else None)
        if known!=6:assert all(c['expected'] is None for c in z['cells'])
        masks+=1
    assert drift_cases>0 and zero_margin_cases>0
    return dict(tables=len(cases),exact_cells=exact_cells,display_cells=display_cells,display_margin_drift_cases=drift_cases,zero_margin_tables=zero_margin_cases,sparse_masks=masks,mismatches=0,scope='Independent descriptive product-of-margins algebra and high precision Decimal display audit; selected synthetic abstract counts, no inference, personal ranking or host parity.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
