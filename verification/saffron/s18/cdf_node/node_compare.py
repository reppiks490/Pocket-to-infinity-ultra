import json,subprocess
from pathlib import Path
from cdf_distance import evaluate
def main():
 cases=[]
 for i in range(60):
  for rows in [[(10**22+i,1,0),(10**22+i+1,0,1)],[(-3,i%3,2),(0,1,i%4),(7,2,1)]]:
   o=dict(items=[dict(point=str(x),a=str(a),b=str(b)) for x,a,b in rows]);cases.append(dict(input=o,expected=evaluate(o)))
 for rows in [[(0,0,1)],[(0,1,1)],[(i,int(i==0),int(i==63)) for i in range(64)]]:
  o=dict(items=[dict(point=str(x),a=str(a),b=str(b)) for x,a,b in rows]);cases.append(dict(input=o,expected=evaluate(o)))
 cmd=['node',str(Path(__file__).with_name('node_oracle.mjs'))]
 r=subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True,check=True);out=json.loads(r.stdout)
 cases[0]['expected']['cdf_area']='0';assert subprocess.run(cmd,input=json.dumps(cases).encode(),capture_output=True).returncode!=0
 out.update(mutant_rejected=True,scope='independent Node BigInt integer subset, not installed host')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
