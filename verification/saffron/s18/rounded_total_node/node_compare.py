"""Run fixed Python integer-label cases against independent Node BigInt rounding."""
import itertools,json,subprocess
from pathlib import Path
from rounded_total import evaluate
def label(x,m='half_even'):return dict(display=str(x),places=0,mode=m)
def main():
 cases=[]
 def add(a,b,t):
  o=dict(labels=[a,b],total=t);cases.append(dict(input=o,expected=evaluate(o)))
 ls=[label(n,m) for n,m in itertools.product(range(-2,3),['half_even','half_up'])]
 # Fixed symmetric and tie boundaries; no arbitrary runtime tools.
 for a,b,t in itertools.product(ls,ls,[label(i,m) for i,m in itertools.product(range(-5,6),['half_even','half_up'])]):add(a,b,t)
 for i in range(60):add(label(10**22+i),label(-10**22-i),label(0))
 cmd=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 p=subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True,check=True);out=json.loads(p.stdout)
 cases[0]['expected']['compatible']=not cases[0]['expected']['compatible']
 assert subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True).returncode!=0
 out.update(mutant_rejected=True,scope='independent Node BigInt integer label grid, not installed host')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
