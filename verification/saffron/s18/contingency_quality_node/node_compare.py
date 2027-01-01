import json,random,itertools,subprocess
from contingency import evaluate
from contingency_display import evaluate as display
from sparse_contingency import sparse
def main():
 cases=[[list(x[:2]),list(x[2:])] for x in itertools.product(range(4),repeat=4)]
 rng=random.Random(2337)
 for i in range(43):
  n=2+i%5;k=2+(i*7)%5;cases.append([[rng.randrange(0,10**12) for _ in range(k)] for _ in range(n)])
 cases.extend([[[0]*16 for _ in range(16)],[[999999999999]*16 for _ in range(16)]])
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));fields=0;display_cells=0
 for a,z in zip(cases,got,strict=True):
  r=evaluate({'counts':a});assert [str(r['total']),r['descriptive_chi_square'],r['zero_expected_cells']]==[z['total'],z['metric'],z['zero']];fields+=3
  for x,y in zip(r['cells'],z['cells'],strict=True):
   assert [x[k] for k in ('expected','residual','contribution')]==[y[k] for k in ('expected','residual','contribution')];fields+=3
  for t,(p,m) in enumerate([(p,m) for p in (0,2,12,40) for m in ('half_even','half_up')]):
   d=display({'counts':a,'places':p,'mode':m});assert [x['display_expected'] for x in d['cells']]==[x['displays'][t] for x in z['cells']]
   fields+=len(d['cells']);display_cells+=len(d['cells'])
 d=sparse({'cells':[[{}, {'value':0}],[{'value':1},{'value':2}]],'places':0,'mode':'half_even'});assert d['full_total'] is None and d['column_margins'][1]['full_total']==2 and all(x['expected'] is None for x in d['cells'])
 return dict(tables=len(cases),display_cells=display_cells,exact_fields=fields,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent Node BigInt rational residuals, expected contributions and rounded displays, abstract count tables; no inference or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
