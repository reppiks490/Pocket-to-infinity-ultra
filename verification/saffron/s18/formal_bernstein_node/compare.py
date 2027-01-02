"""Fixed synthetic Python versus independently authored Node rational oracle."""
import json,random,subprocess
from fractions import Fraction
from bernstein_display import evaluate
def main():
 rng=random.Random(89);cases=[]
 for i in range(301):
  n=i%13;k=1+i%(n+1)
  a=[f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}' for _ in range(k)]
  cases.append(dict(power=a,degree=n,queries=[f'{j}/12' for j in range(13)],places=i%41))
 p=subprocess.run(['node','oracle.mjs'],input=json.dumps(cases),text=True,capture_output=True,check=True)
 result=json.loads(p.stdout);assert len(result)==len(cases)
 checks=0
 for d,z in zip(cases,result):
  r=evaluate(d);keys=('global','left','right','subdivision')
  y=dict(basis=[r[k] for k in ('bernstein','left','right')],bounds=[r[k+'_bounds'] for k in keys],queries=[q['value'] for q in r['queries']],ends=[[str(Fraction(v)) for v in r['display_bounds'][k]['display']] for k in keys])
  assert y==z
  checks+=3*(d['degree']+1)+8+len(d['queries'])+8
 return dict(cases=len(cases),fraction_fields=checks,mismatches=0,scope='Independent fixed Node rational arithmetic oracle, not installed Pocket or browser parity. Abstract formal unit interval only.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
