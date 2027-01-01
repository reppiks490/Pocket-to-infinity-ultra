"""Fixed abstract integer interpolation comparisons, not host invocation."""
import json,subprocess,itertools
from pathlib import Path
from level_set import evaluate
def main():
 cases=[]
 def add(xs,ys):
  o=dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],target='0')
  cases.append(dict(input=o,expected=evaluate(o)))
 for ys in itertools.product((-1,0,1),repeat=5):add(range(0,10,2),ys)
 for i in range(60):add([10**22+i,10**22+i+2],[-1,1])
 add(range(0,128,2),[(-1)**i for i in range(64)])
 cmd=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 r=subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True,check=True)
 out=json.loads(r.stdout)
 cases[-1]['expected']['components'][0]['lower']='0'
 assert subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True).returncode!=0
 out.update(mutant_rejected=True,scope='independent Node BigInt integer subset, not installed host')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
