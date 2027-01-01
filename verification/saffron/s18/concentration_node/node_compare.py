import subprocess,json
from pathlib import Path
from concentration import evaluate
def main():
 cases=[]
 for i in range(60):
  for v in [[10**22+i,10**22+i+1],[0,i,2*i+1,3*i]]:
   o=dict(values=list(map(str,v)));cases.append(dict(input=o,expected=evaluate(o)))
 for v in [[0]*64,[0]*63+[1],list(range(64))]:
  o=dict(values=list(map(str,v)));cases.append(dict(input=o,expected=evaluate(o)))
 cmd=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 r=subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True,check=True)
 out=json.loads(r.stdout);cases[0]['expected']['gini']='0';assert subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True).returncode!=0
 out.update(mutant_rejected=True,scope='independent Node BigInt integer subset, not installed host')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
