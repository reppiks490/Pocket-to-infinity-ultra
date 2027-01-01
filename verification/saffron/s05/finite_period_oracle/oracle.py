"""Exhaustive finite compatibility, independent pair-distance relation."""
import itertools,json
from fractions import Fraction as F
from finite_period import evaluate
from sparse_finite_period import sparse
def main():
    full=sp=full_periods=sp_periods=checks=transitive=collapse=0
    for n in range(2,9):
      for a in itertools.product(('0','1'),repeat=n):
        r=evaluate({'values':list(a),'periods':list(range(1,n))})
        for k,x in enumerate(r['candidates'],1):
          pattern=a[:k];bad=[i for i in range(k,n) if a[i]!=a[i-k]]
          ok=all(v==pattern[i%k] for i,v in enumerate(a))
          assert x['compatible']==ok and x['whole_repeats']==(ok and n%k==0) and x['mismatch_indices']==bad
          assert (x['matches'],x['mismatches'],x['comparisons'])==(n-k-len(bad),len(bad),n-k)
          full_periods+=1;checks+=6
        full+=1
    for n in range(2,8):
      for a in itertools.product(('0','1',None),repeat=n):
        r=sparse({'positions':[{} if v is None else {'value':v} for v in a],'periods':list(range(1,n))});complete=None not in a;obs=sum(v is not None for v in a)
        for k,x in enumerate(r['candidates'],1):
          pairs=[(i,j) for i,j in itertools.combinations(range(n),2) if a[i] is not None and a[j] is not None]
          direct=[(i,j) for i,j in pairs if j-i==k];m=[j for i,j in direct if a[i]!=a[j]]
          conflicts={(i%k) for i,j in pairs if (j-i)%k==0 and a[i]!=a[j]}
          status='disproven' if conflicts else 'verified' if complete else 'compatible_with_observations' if obs else 'unobserved'
          assert (x['known_direct_pairs'],x['direct_mismatches'],x['direct_mismatch_indices'],x['conflicting_residues'],x['status'])==(len(direct),len(m),m,sorted(conflicts),status)
          assert x['direct_coverage']==str(F(len(direct),n-k))
          assert x['full_compatible']==(False if conflicts else True if complete else None)
          assert {w['residue'] for w in x['witnesses']}==conflicts
          for w in x['witnesses']:
            i,j=w['first'],w['conflict'];assert i<j and (j-i)%k==0 and a[i] is not None and a[j] is not None and a[i]!=a[j]
          if conflicts and not m:transitive+=1
          sp_periods+=1;checks+=8
        sp+=1
    for i in range(60):
        a=999999999999-i;v=[str(a),f'{a-1}.999999999999']
        assert evaluate({'values':v,'periods':[1]})['candidates'][0]['compatible']==False
        if float(v[0])==float(v[1]):collapse+=1
    assert collapse==60 and transitive>0
    x=evaluate({'values':['0']*128,'periods':list(range(1,65))});assert len(x['candidates'])==64 and all(c['compatible'] for c in x['candidates'])
    return dict(full_sequences=full,sparse_sequences=sp,full_candidates=full_periods,sparse_candidates=sp_periods,exact_fields=checks,transitive_conflict_missed_by_direct_only=transitive,float_collapses=collapse,max_positions=128,max_candidates=64,mismatches=0,scope='Exact finite abstract sequence constraints; not prediction, extrapolation, signal or time.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
