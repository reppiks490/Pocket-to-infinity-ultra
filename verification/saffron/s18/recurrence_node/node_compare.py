"""Independent Node BigInt rational basis-completion oracle."""
import json,random,subprocess
from fractions import Fraction as F
from recurrence import evaluate
from sparse_recurrence import sparse
def main():
 r=random.Random(1907);cases=[]
 def frac():return str(F(r.randrange(-7,8),r.randrange(1,8)))
 for i in range(240):
  k=r.randrange(1,9);cases.append(dict(c=[frac() for _ in range(k)],s=[frac() for _ in range(k)],b=frac(),n=r.randrange(k,33),mask=[r.randrange(2) for _ in range(k)]))
 for i in range(60):cases.append(dict(c=['1','-1'],s=[str(999999999999-i)]*2,b='1/999999999999',n=8,mask=[1,0]))
 cases.append(dict(c=['1']+['0']*7,s=['0']*8,b='0',n=32,mask=[1]*8))
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));checks=0
 for d,z in zip(cases,got,strict=True):
  x=dict(coefficients=d['c'],seeds=d['s'],bias=d['b'],terms=d['n']);assert evaluate(x)['values']==z['values']
  x.update(seeds=[{} if m else {'value':s} for s,m in zip(d['s'],d['mask'])],places=2,mode='half_even')
  assert sparse(x)['forms']==z['forms'];checks+=d['n']*(len(d['c'])+3)
 assert got[-1]['forms'][-1]['exact'] is None
 return dict(cases=len(cases),exact_fields=checks,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent exact rational finite formal recurrence and basis completion, not installed-host or predictive capability.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
