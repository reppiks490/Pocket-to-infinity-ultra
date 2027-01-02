"""Independent exact median rank-count and roundtrip envelope validation."""
import json,random,copy
from fractions import Fraction as F
from dispersion_fast import evaluate
from sparse_dispersion import sparse
from compact_dispersion import pack,expand,dump
def select(a,k):
    return next(x for x in a if sum(y<x for y in a)<=k<sum(y<=x for y in a))
def med(a):return (select(a,(len(a)-1)//2)+select(a,len(a)//2))/2
def main():
    rng=random.Random(9218);cases=[]
    for n in (1,2,3,16,31,64,127,128):
        a=[f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(999000000000,999999999999)}' for _ in range(n)]
        cases.append(a);cases.append(list(reversed(a)));cases.append([v[1:] if v.startswith('-') else '-'+v for v in a])
    checks=0
    for vals in cases:
        a=list(map(F,vals));mu=sum(a,F(0))/len(a);md=med(a);u=[abs(x-mu) for x in a];v=[abs(x-md) for x in a]
        r=evaluate(dict(values=vals))
        assert list(map(F,[r[k] for k in ('mean','median','mean_absolute_deviation_about_mean','mean_absolute_deviation_about_median','median_absolute_deviation','range')]))==[mu,md,sum(u,F(0))/len(a),sum(v,F(0))/len(a),med(v),max(a)-min(a)]
        checks+=6
        for i,x in enumerate(r['rows']):assert [F(x[k]) for k in ('value','absolute_from_mean','absolute_from_median')]==[a[i],u[i],v[i]];checks+=3
    compact_cases=0;controls=0
    for mask in range(16):
        d=dict(values=[{'value':cases[-3][i]} if mask>>i&1 else {} for i in range(4)],places=40,mode='half_up');packet=pack(d)
        assert dump(expand(json.loads(dump(packet))))==dump(sparse(d));compact_cases+=1
        for edit in (lambda q:q['payload'].update(complete=not q['payload']['complete']), lambda q:q['payload']['records'][0].update(index=True), lambda q:q['payload'].update(coverage='0/0')):
            q=copy.deepcopy(packet);edit(q)
            try:expand(q)
            except ValueError:controls+=1
            else:raise AssertionError('tamper accepted')
    return dict(vectors=len(cases),exact_fields=checks,compact_roundtrips=compact_cases,tamper_refusals=controls,mismatches=0,scope='Independent rank-count reference and fixed single-copy expansion checks of abstract values; no performance/installed host claim.')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
