"""Fixed Node BigInt comparison and exact canonical JSON transport."""
import json,subprocess
from affine import evaluate
def run():
 cases=[]
 for i in range(64):
  if i<32:m=[['1','-1','0'],['0','1','0']];p=[[str(10**26+j),str(10**26)] for j in range(1,5)]
  else:m=[[str(i)+'/7','-1/3','3/5'],['0','2/9','-1/7']];p=[[str(j)+'/13',str(-j)+'/11'] for j in range(1,5)]
  o={'matrix':m,'points':p};cases.append({'input':o,'output':evaluate(o)})
 raw=json.dumps(cases,separators=(',',':')).encode()
 p=subprocess.run(['node','check.mjs'],input=raw,capture_output=True,check=True,timeout=15);r=json.loads(p.stdout)
 assert r['cases']==64 and r['coordinate_checks']==512 and r['naive_number_cancellation']==128 and r['mismatches']==0
 # Verify that an intentionally corrupted returned coordinate is rejected.
 cases[0]['output']['transformed'][0][0]='0'
 q=subprocess.run(['node','check.mjs'],input=json.dumps(cases).encode(),capture_output=True,timeout=15)
 assert q.returncode!=0
 r['altered_coordinate_detected']=True;r['scope']='Actual isolated Python and Node comparison, no installed host or external dispatch.'
 return r
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
