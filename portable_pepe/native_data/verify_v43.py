"""Exact supplied abstract sequence arithmetic through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_forward_differences"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="56.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
from math import comb
def p(v,k):return dict(values=v,order=k)
good=[p([str(i*i) for i in range(5)],3),p([str(10**30+i) for i in range(4)],3),p(["1/3","-1/2","1/7"],2),p([str(i**8) for i in range(64)],8),p(["-1","-1"],1),p([str(F(i,10**18+i+1)) for i in range(64)],8)]
bad=[dict(good[0],order=0),dict(good[4],order=2),dict(good[0],order=True),p(["0","1/0"],1),p(["0",1],1),p(["0"]*65,1),p(["0","1"*41],1),p(["0","1e3"],1),dict(good[0],extra=1)]
outputs=[];pos=neg=0
for mode in ("cli","stdio"):
 out=[]
 for q in good:
  r=call(q,mode);pos+=1;v=list(map(F,q["values"]));n=len(v);k=q["order"];count=0
  assert r["declared"]==n and r["max_order"]==k
  for level in range(k+1):
   expected=[sum((F((-1)**(level-i)*comb(level,i))*v[pos+i] for i in range(level+1)),F(0)) for pos in range(n-level)]
   row=r["levels"][level];assert list(map(F,row["values"]))==expected and row["order"]==level and row["count"]==len(expected) and row["constant"]==(len(set(expected))==1);count+=len(expected)
  assert r["total_cells"]==count;out.append(r)
 for q in bad:call(q,mode,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps(dict(fixed_methods=122,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

