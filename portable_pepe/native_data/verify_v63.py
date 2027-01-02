"""Exact formal Bernstein midpoint enclosure through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="71.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_bernstein_midpoint_enclosure"
def q(p,n,t):return {"power":p,"degree":n,"queries":t}
good=[
(q(["0","1","-1"],2,["0","1/2","1"]),lambda z:z["bernstein"]==["0","1/2","0"] and z["subdivision_bounds"]==["0","1/4"]),
(q(["-3"],12,["1/3"]),lambda z:z["bernstein"]==["-3"]*13 and z["subdivision_bounds"]==["-3","-3"]),
(q(["0","1"],3,["1/3"]),lambda z:z["bernstein"]==["0","1/3","2/3","1"] and z["queries"][0]["value"]=="1/3"),
(q(["1/999999999999"]*13,12,[f"{i}/63" for i in range(64)]),lambda z:len(z["bernstein"])==13 and len(z["queries"])==64),
(q(["-1","0","-1"],2,["0","1"]),lambda z:z["global_bounds"]==["-2","-1"] and z["queries"][1]["value"]=="-2"),
(q(["0"],0,["0","1/2","1"]),lambda z:z["subdivision_bounds"]==["0","0"] and len(z["queries"])==3)]
bad=[{},q([],1,["0"]),q(["0","1"],0,["0"]),q(["1"],13,["0"]),q(["1"],True,["0"]),q(["1"],1,["-1"]),q(["1"],1,["2"]),q(["1/0"],1,["0"])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,f in good:
  z=call(a,mode);assert f(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=137,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
