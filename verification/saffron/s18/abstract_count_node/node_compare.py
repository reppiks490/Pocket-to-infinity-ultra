"""Fixed synthetic abstract percentage partition cases, independent Node BigInt."""
import itertools,json,subprocess
from pathlib import Path
from count_partition import evaluate
def label(x,p,m):return dict(display=x,places=p,mode=m)
def main():
 cases=[]
 def add(n,ls):
  o=dict(denominator=n,categories=[dict(id=str(i),label=v) for i,v in enumerate(ls)])
  cases.append(dict(input=o,expected=evaluate(o)))
 for n,m in itertools.product(range(1,13),['half_even','half_up']):
  for vals in itertools.product(['0','25','33','50','67','75','100'],repeat=3):add(n,[label(v,0,m) for v in vals])
 for n in range(1,31):
  for x,y in [('33.3','66.7'),('50.0','50.0'),('0.0','100.0')]:
   add(n,[label(x,1,'half_even'),label(y,1,'half_up')])
 cmd=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 p=subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True,check=True);out=json.loads(p.stdout)
 cases[0]['expected']['compatible']=not cases[0]['expected']['compatible']
 assert subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True).returncode!=0
 out.update(mutant_rejected=True,scope='synthetic abstract small category counts, independent Node oracle, not installed host')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
