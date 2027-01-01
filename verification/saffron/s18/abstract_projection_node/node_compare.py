"""Generate fixed synthetic integer vectors and compare Node independent oracle."""
import subprocess,json,sys
from pathlib import Path
from projection import evaluate
def main():
 cases=[]
 for i in range(60):
  for v,a in [([10**22+i,10**22+i+1],[1,1]),([-i,2*i+1,i+3],[2,-3,1])]:
   o=dict(vector=list(map(str,v)),axis=list(map(str,a)));cases.append(dict(input=o,expected=evaluate(o)))
 for v,a in [([0,0],[1,2]),([1,2],[0,0]),(list(range(32)),list(range(32)))]:
  o=dict(vector=list(map(str,v)),axis=list(map(str,a)));cases.append(dict(input=o,expected=evaluate(o)))
 command=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 r=subprocess.run(command,input=json.dumps(cases).encode(),capture_output=True,check=True)
 result=json.loads(r.stdout);cases[0]['expected']['residual'][0]='0'
 bad=subprocess.run(command,input=json.dumps(cases).encode(),capture_output=True);assert bad.returncode!=0
 result.update(mutant_rejected=True,scope='local integer subset; independent Node BigInt oracle, not installed host')
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
