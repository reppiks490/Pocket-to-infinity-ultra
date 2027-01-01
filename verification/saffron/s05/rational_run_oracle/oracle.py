"""Exhaustive small binary/ternary sequences and gaps with independent groupby."""
import itertools,json
from fractions import Fraction as F
from run_length import evaluate,decode
from sparse_run_length import sparse
def runs(a):
    out=[];i=0
    for v,g in itertools.groupby(a):
        length=sum(1 for _ in g)
        if v is not None:out.append(dict(start=i,end=i+length,length=length,value=str(v)))
        i+=length
    return out
def main():
    full=sp=fields=naive=collapse=0
    for n in range(1,7):
      for a in itertools.product(('0','1','2/3'),repeat=n):
        r=evaluate({'values':list(a)});g=runs(a);k=len(g)
        assert r['runs']==g and decode({'runs':g})==list(a)
        assert (r['transition_count'],r['run_count'],r['run_fraction'],r['longest_run'])==(k-1,k,str(F(k,n)),max(x['length'] for x in g));full+=1;fields+=6+len(a)
    for n in range(1,8):
      for a in itertools.product(('0','1',None),repeat=n):
        r=sparse({'positions':[{} if v is None else {'value':v} for v in a]});g=runs(a);k=sum(v is not None for v in a);edges=[(x,y) for x,y in zip(a,a[1:]) if x is not None and y is not None];c=sum(x!=y for x,y in edges)
        assert r['observed_runs']==g and r['observed_count']==k and r['known_adjacent_edges']==len(edges) and r['known_transitions']==(c if edges else None)
        assert r['full_transition_count']==(c if k==n else None) and r['full_run_count']==(len(g) if k==n else None)
        assert r['adjacent_coverage']==(str(F(len(edges),n-1)) if n>1 else None)
        assert r['coverage']==str(F(k,n));sp+=1;fields+=8
        if len(runs([v for v in a if v is not None]))!=len(g):naive+=1
    for i in range(60):
      a=999999999999-i;v=[str(a),f'{a-1}.999999999999',str(a)]
      r=evaluate({'values':v});assert r['run_count']==3 and decode({'runs':r['runs']})==list(map(str,map(F,v)))
      if len(list(itertools.groupby(map(float,v))))==1:collapse+=1
    assert collapse==60 and naive>0
    a=['0','1']*128;assert decode({'runs':evaluate({'values':a})['runs']})==a
    return dict(full_sequences=full,sparse_sequences=sp,exact_fields=fields,naive_gap_bridges=naive,float_collapses=collapse,max_positions=256,mismatches=0,scope='Exhaustive bounded abstract sequence cases; no inference, time, physical or financial use.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
