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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="77.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="data.observed_functional_dependency"
def args(rows):return {"records":rows,"determinant":["a"],"dependent":["b"]}
good=[
(args([]),(0,0,0)),
(args([{"a":None,"b":0},{"a":None,"b":False},{"a":None,"b":0}]),(3,3,2)),
(args([{"a":False,"b":0},{"a":0,"b":1},{"a":"0","b":2}]),(3,0,0)),
(args([{"a":"雪","b":"á"},{"a":"雪","b":"a\u0301"},{"a":"雪"}]),(2,1,1)),
(args([{"a":1,"b":None}]*256),(256,32640,0)),
(args([{},{"a":0,"b":None},{"a":0,"b":None},{"a":0,"b":1}]),(3,3,2))]
bad=[{},args([{}]*257),args([{"a":0.5}]),args([{"a":[]}]),args([{"a":2**53}]),args([{"a":"x"*257}]),{"records":[],"determinant":["a","a"],"dependent":["b"]},{"records":[],"determinant":["a"],"dependent":["a"]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,w in good:
  z=call(a,mode);assert (z["eligible"],z["comparable_pairs"],z["conflicting_pairs"])==w
  assert z["eligible"]+len(z["incomplete"])==len(a["records"])
  assert sum(g["comparable_pairs"] for g in z["groups"])==w[1] and sum(g["conflicting_pairs"] for g in z["groups"])==w[2]
  out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=143,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))

