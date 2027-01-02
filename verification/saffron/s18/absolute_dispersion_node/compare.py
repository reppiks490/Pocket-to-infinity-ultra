import json,random,subprocess
from fractions import Fraction
from dispersion_display import evaluate,METRICS
def main():
 rng=random.Random(91);cases=[]
 for i in range(301):
  n=1+i%16 if i%5 else 1+i%128
  a=[f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}' for _ in range(n)]
  if i%5==0:a=[f'999999999999.{j:012d}' for j in range(n)]
  if i%19==0:a=['0']*n
  cases.append(dict(values=a,places=i%41,mode='half_even' if i%2 else 'half_up'))
 out=json.loads(subprocess.run(['node','oracle.mjs'],input=json.dumps(cases),text=True,capture_output=True,check=True).stdout);assert len(out)==len(cases)
 fields=0
 for d,z in zip(cases,out):
  r=evaluate(d);a=[[str(Fraction(r[k])) for k in METRICS]]+[[str(Fraction(r[g][k])) for k in METRICS] for g in ('display','counterfactual_round_first','counterfactual_delta')]
  assert a==z;fields+=24
 return dict(cases=len(cases),fields=fields,mismatches=0,scope='Independent fixed Node BigInt arithmetic vs Python exact Fraction; synthetic abstract values only; not installed host/browser parity.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
