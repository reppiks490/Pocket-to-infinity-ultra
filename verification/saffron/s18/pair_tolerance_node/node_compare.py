import json,random,subprocess
from fractions import Fraction as F
from pair_tolerance import compare
from tolerance_display import evaluate
from sparse_tolerance import sparse
def main():
    rng=random.Random(2307);pool=['-2.5','-1/3','-0.051','0','0.049','0.051','1/3','1','2.5']
    cases=[(rng.choice(pool),rng.choice(pool),rng.choice(['0','0.01','0.1']),rng.choice(['0','1/100'])) for _ in range(180)]
    for i in range(60):
        n=999999999900+i;cases.append((str(n),f'{n-1}.999999999999','0','0'))
    for _ in range(59):cases.append((f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}',f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}','0.01','1/3'))
    cases.extend([('0','0.010000000001','0.01','0'),('0.049','0.051','0.01','0')])
    got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps([[[str(F(v).numerator),str(F(v).denominator)] for v in d] for d in cases]).encode()))
    n=fp=ff=0
    for (x,y,a,r),(e,ds) in zip(cases,got,strict=True):
        z=compare(F(x),F(y),F(a),F(r));assert [z[k] for k in ('within','absolute_pass','relative_pass')]==[e['within'],e['abs_pass'],e['rel_pass']]
        assert F(z['margin'])==F(*map(int,e['margin']));n+=4
        for (p,m),d in zip([(p,m) for p in (0,1,2,12,40) for m in ('half_even','half_up')],ds,strict=True):
            z=evaluate({'pairs':[{'reference':x,'candidate':y}],'absolute':a,'relative':r,'places':p,'mode':m})['records'][0]
            assert z['display_within']==d['within'] and F(z['display_margin'])==F(*map(int,d['margin']))
            effect='unchanged' if e['within']==d['within'] else 'apparent_false_pass' if d['within'] else 'apparent_false_fail'
            assert z['decision_effect']==effect
            fp+=effect=='apparent_false_pass';ff+=effect=='apparent_false_fail';n+=3
    assert fp>0 and ff>0
    d=sparse({'pairs':[{}, {'reference':'0','candidate':'0'}],'absolute':'0','relative':'0','places':1,'mode':'half_even'})
    assert d['observed_pairs']==1 and d['full_passed'] is None and d['records'][0]['within'] is None
    return dict(cases=len(cases),rounded_cases=10*len(cases),exact_fields=n,apparent_false_pass=fp,apparent_false_fail=ff,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent Node BigInt cross-product reference tolerance and rounded display counterfactual. Synthetic selected data, not empirical rates or installed host proof.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
