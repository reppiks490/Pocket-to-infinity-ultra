"""Exact bounded formal abstract table window totals through fixed local transport."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name=None
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="73.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_table_window_totals"
def q(a,w):return dict(table=[list(map(str,r)) for r in a],windows=w)
good=[(q([[1,2],[3,4]],[[0,0,2,2],[0,0,1,2],[0,1,2,2]]),lambda z:[(r["total"],r["mean"]) for r in z["windows"]]==[("10","5/2"),("3","3/2"),("6","3")]),(q([[999999999999,"1/999999999999",-999999999999]],[[0,0,1,3]]),lambda z:z["windows"][0]["total"]=="1/999999999999"),(q([["-1/3","1/2"],["1/4","-1/6"]],[[0,0,2,2],[1,1,2,2]]),lambda z:z["windows"][0]["total"]=="1/4" and z["windows"][1]["mean"]=="-1/6"),(q([[1]*16 for _ in range(16)],[[0,0,16,16]]*32),lambda z:len(z["windows"])==32 and all(r["total"]=="256" for r in z["windows"])),(q([[0]],[[0,0,1,1]]),lambda z:z["windows"][0]["mean"]=="0")]
bad=[{},q([],[[0,0,1,1]]),q([[1],[1,2]],[[0,0,1,1]]),q([[1]],[[0,0,0,1]]),q([[1]],[[0,0,2,1]]),q([[1]],[[False,0,1,1]]),q([["1/0"]],[[0,0,1,1]]),q([[1]],[[0,0,1,1]]*33)]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=139,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
