"""Independent v37 exact independent interval benchmark: no physical or external claims."""
import sys,pathlib,subprocess,json,random
from fractions import Fraction as F
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_interval_arithmetic"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[dict(jsonrpc="2.0",id=1,method="initialize",params={"protocolVersion":"2025-11-25"}),dict(jsonrpc="2.0",id=2,method="tools/call",params={"name":name,"arguments":a})]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="37.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
import operator
ops={"add":operator.add,"subtract":operator.sub,"multiply":operator.mul,"divide":operator.truediv}
cases=[]
for i in range(12):
 d=10**35+37+i;off=10**24 if i%3==0 else 0
 op=("add","subtract","multiply","divide")[i%4]
 a=F(off*d+1,d);b=F(off*d+7,d);c=F(-11,d+2) if i%2 else F(2,d+2);e=c+F(5,d+2)
 cases.append(dict(op=op,left=[str(a),str(b)],right=[str(c),str(e)]))
# Include exact sign transitions and explicit possible-zero division.
cases[3]=dict(op="divide",left=["-1/3","2/3"],right=["-1/7","1/11"])
cases[7]=dict(op="divide",left=["-1/9007199254740991","2/9007199254740991"],right=["-3/999999999999999999999999999999","-1/999999999999999999999999999999"])
pos=neg=fields=points=0
for a in cases:
 l,h=map(F,a["left"]);m,n=map(F,a["right"]);op=a["op"]
 if op=="divide" and m<=0<=n:exp=None
 else:
  vals=[ops[op](l+(h-l)*F(i,16),m+(n-m)*F(j,16)) for i in range(17) for j in range(17)];points+=len(vals);exp=[str(min(vals)),str(max(vals))]
 prev=None
 for mode in ("cli","stdio"):
  r=call(a,mode);pos+=1
  assert r["bounds"]==exp and list(map(F,r["left"]))==list(map(F,a["left"])) and list(map(F,r["right"]))==list(map(F,a["right"])) and r["op"]==op and r["assumption"]=="independent_set_membership"
  assert r["status"]==("bounded" if exp else "undefined_possible_zero") and r["width"]==(str(F(exp[1])-F(exp[0])) if exp else None);fields+=7
  if prev is not None:assert r==prev
  prev=r
for mode in ("cli","stdio"):
 a=cases[0]
 for x in [dict(a,left=["+1/0","2"]),dict(a,right=["3","2"]),dict(a,op="sqrt"),dict(a,left=["9"*101,"2"])]:call(x,mode,True);neg+=1
print(json.dumps(dict(workloads=12,independent_rational_grid_points=points,field_assertions=fields,positive=pos,refusals=neg,local_only=True,external_host=False)))
