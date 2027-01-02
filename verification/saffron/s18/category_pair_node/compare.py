import random,json,subprocess
from pair_display import evaluate,METRICS
def main():
 rng=random.Random(90);cases=[]
 for i in range(301):
  n=1+i%128;counts=[rng.randrange(0,999999999999) for _ in range(n)]
  if i%17==0:counts=[0]*n
  if i%19==0:counts=[1]+[0]*(n-1)
  cases.append(dict(categories=[dict(id=f'C{j}',count=k) for j,k in enumerate(counts)],places=i%41,mode='half_even' if i%2 else 'half_up'))
 out=json.loads(subprocess.run(['node','oracle.mjs'],input=json.dumps(cases),text=True,capture_output=True,check=True).stdout)
 fields=0;assert len(out)==len(cases)
 for d,z in zip(cases,out):
  r=evaluate(d);a=dict(exact=[r[k] for k in METRICS],display=[r['percentage_display'][k] for k in METRICS],effective=r['effective_categories'],rows=[[x[k] for k in ('share','share_pct','same_with','same_with_pct','same_without','same_without_pct')] for x in r['rows']])
  assert a==z;fields+=9+6*len(r['rows'])
 return dict(cases=len(cases),fields=fields,mismatches=0,scope='Fixed synthetic category counts; independent Node BigInt arithmetic vs Python Fraction, not installed host or browser parity.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
