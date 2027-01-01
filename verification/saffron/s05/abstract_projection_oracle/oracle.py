"""Independent abstract rational projection/rounding oracle; standard library."""
from fractions import Fraction as F
from decimal import Decimal, localcontext, ROUND_HALF_EVEN, ROUND_HALF_UP
from itertools import product
from pathlib import Path
import json,hashlib
from projection import evaluate
from display import evaluate as display
from sparse_projection import evaluate as sparse
def check(v,a):
    v,a=list(map(F,v)),list(map(F,a))
    x=evaluate(dict(vector=list(map(str,v)),axis=list(map(str,a))))
    n=sum(t*t for t in v); m=sum(t*t for t in a); d=sum(t*u for t,u in zip(v,a))
    assert F(x['vector_norm_squared'])==n and F(x['axis_norm_squared'])==m and F(x['dot'])==d
    if m==0:
        assert x['status']=='undefined_zero_axis' and x['projection'] is None
        return x
    p,r=map(lambda z:list(map(F,z)),(x['projection'],x['residual']))
    assert all(t*m==d*u for t,u in zip(p,a))
    assert all(t+u==w for t,u,w in zip(p,r,v))
    assert sum(t*u for t,u in zip(r,a))==0
    assert F(x['projection_norm_squared'])==d*d/m
    assert F(x['residual_norm_squared'])==(n*m-d*d)/m
    assert x['cosine_squared']==(str(d*d/(n*m)) if n else None)
    assert x['dot_sign']==(d>0)-(d<0)
    return x
def decimal_round(x,p,mode):
    f=F(x)
    with localcontext() as c:
        c.prec=1800
        d=(Decimal(f.numerator)/Decimal(f.denominator)).quantize(Decimal(1).scaleb(-p),rounding={'half_even':ROUND_HALF_EVEN,'half_up':ROUND_HALF_UP}[mode])
        return F(d)
def main():
    cases=[];losses=0;rounds=0
    for i in range(60):
        v=[str(10**22+i),str(10**22+i+1)]
        a=['1','1']; x=check(v,a);cases.append(x)
        if float(v[0])==float(v[1]) and x['residual']!=['0','0']:losses+=1
        cases.append(check([str(-i),str(i+1),str(F(i,7))],['2','-3','1/9']))
    cases.append(check(['0','0'],['1','2']))
    cases.append(check(['1','0'],['0','0']))
    cases.append(check([str(i-16) for i in range(32)],[str(i%5-2) for i in range(32)]))
    for v,a,p,m in product((['1','0'],['-1','2'],['3/2','-5/2'],['10000000000000000000001','10000000000000000000000']), (['1','2'],['1','1'],['0','0']),(0,1,2,32),('half_even','half_up')):
        x=display(dict(vector=v,axis=a,places=p,mode=m));rows=x['presentation']['rows']
        for i,row in enumerate(rows):
            for field,key in [('vector','vector_display'),('axis','axis_display'),('projection','projection_display'),('residual','residual_display')]:
                if x[field] is None:assert row[key] is None
                else:
                    assert F(row[key])==decimal_round(x[field][i],p,m);rounds+=1
        if x['projection'] is not None:
            drift=sum(F(row['residual_display'])*F(t) for row,t in zip(rows,a))
            assert F(x['presentation']['rounded_residual_dot_exact_axis'])==drift
            assert abs(drift)<=F(1,10**p)*sum(abs(F(t)) for t in a)/2
    masks=0
    for bits in product((0,1),repeat=6):
        items=[dict(id=str(i),**({'vector':str(i-1)} if bits[2*i] else {}),**({'axis':str(i)} if bits[2*i+1] else {})) for i in range(3)]
        r=sparse(dict(items=items,places=2,mode='half_even'))
        paired=[i for i in items if 'vector' in i and 'axis' in i]
        assert r['paired']==len(paired) and r['complete']==(len(paired)==3)
        assert r['complete_status']==(r['observed_status'] if len(paired)==3 else 'unknown')
        if paired:
            x=check([i['vector'] for i in paired],[i['axis'] for i in paired])
            assert r['observed_metrics']['status']==x['status']
            for i,rec in enumerate([rec for rec in r['records'] if rec['paired']]):
                assert rec['projection']==(x['projection'][i] if x['projection'] is not None else None)
                assert rec['residual']==(x['residual'][i] if x['residual'] is not None else None)
        else:assert r['observed_metrics'] is None
        masks+=1
    # A deliberately wrong residual (zero on nonparallel input) must not satisfy reconstruction.
    mutant=cases[0];assert any(F(a)!=F(p) for a,p in zip(mutant['vector'],mutant['projection']))
    print(json.dumps(dict(scope='abstract arithmetic only',evidence='actual isolated',cases=len(cases),decimal_component_checks=rounds,sparse_masks=masks,naive_float_collapses=losses,wrong_zero_residual_disconfirmed=1,mismatches=0,source_sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ('projection.py','display.py','sparse_projection.py')},limitations='No physical interpretation, installed host, or deployment.'),sort_keys=True))
if __name__=='__main__':main()
