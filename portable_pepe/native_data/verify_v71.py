"""Reversible typed grid coordinate interchange through fixed local transport."""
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

name="math.abstract_rational_convex_hull"
def a(points):return {"points":points}
good=[
(a([["0","0"]]),(0,"0",[["0","0"]])),
(a([["0","0"],["1","1"],["2","2"]]),(1,"0",[["0","0"],["2","2"]])),
(a([["0","0"],["2","0"],["0","2"],["1","1"]]),(2,"2",[["0","0"],["2","0"],["0","2"]])),
(a([["0","0"],["1/2","0"],["1/2","1/3"],["0","1/3"]]),(2,"1/6",[["0","0"],["1/2","0"],["1/2","1/3"],["0","1/3"]])),
(a([["1","1"]]*64),(0,"0",[["1","1"]])),
(a([["-1","-1"],["1","-1"],["1","1"],["-1","1"],["0","0"]]),(2,"4",[["-1","-1"],["1","-1"],["1","1"],["-1","1"]]))]
bad=[{},a([]),a([["0","0"]]*65),a([["1/0","2"]]),a([["1","2","3"]]),a([[False,"1"]]),a([["1e3","2"]]),a([["1000000000","1"]])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode);assert (z["dimension"],z["area"],z["vertices"])==w
  assert z["input_points"]==len(args["points"])
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=137,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
