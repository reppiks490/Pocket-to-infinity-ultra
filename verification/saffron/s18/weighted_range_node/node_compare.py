"""Independent Node BigInt corner witness oracle, integer subset."""
import json,subprocess,random
from pathlib import Path
from weighted_range import evaluate
def row(a,b,c,d):return dict(value_low=str(a),value_high=str(b),weight_low=str(c),weight_high=str(d))
def main():
 cases=[];rng=random.Random(17)
 def add(rs):
  o=dict(rows=rs);cases.append(dict(input=o,expected=evaluate(o)))
 for i in range(256):
  rs=[]
  for j in range(1+i%8):
   a=rng.randint(-20,20);b=a+rng.randint(0,10);c=rng.randint(0,3);d=c+rng.randint(0,7);rs.append(row(a,b,c,d))
  add(rs)
 for i in range(60):
  n=10**20+i;add([row(n,n+1,1,1),row(-n,-n+1,1,1)])
 add([row(0,1,0,0)]);add([row(-1,1,0,2),row(4,5,0,3)])
 cmd=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 p=subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True,check=True);out=json.loads(p.stdout)
 cases[-1]['expected']['minimum']='999';assert subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True).returncode!=0
 out.update(mutant_rejected=True,scope='independent Node BigInt integer corner oracle, no actual mean or installed host')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
