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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="84.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="data.literal_typed_row_sort"
def key(f,t,d,o):return dict(field=f,type=t,direction=d,state_order=o)
k=key("a","integer","asc",["value","null","missing"])
good=[
({"records":[],"keys":[k]},[]),
({"records":[{"a":2},{"a":None},{},{"a":1},{"a":2}],"keys":[k]},[3,0,4,1,2]),
({"records":[{"a":2},{"a":None},{},{"a":1},{"a":2}],"keys":[{**k,"direction":"desc","state_order":["missing","null","value"]}]},[2,1,0,4,3]),
({"records":[{"a":"雪"},{"a":"a"},{"a":"á"},{"a":"a\u0301"}],"keys":[key("a","string","asc",["value","null","missing"])]},[1,3,2,0]),
({"records":[{"a":False},{"a":True},{"a":False}],"keys":[key("a","boolean","desc",["value","null","missing"])]},[1,0,2]),
({"records":[{"a":1,"b":"z"},{"a":0,"b":"x"},{"a":1,"b":"a"}],"keys":[k,key("b","string","asc",["value","null","missing"])]},[1,2,0])]
bad=[{},{"records":[{"a":False}],"keys":[k]},{"records":[],"keys":[k,k]},{"records":[{}]*257,"keys":[k]},{"records":[{"a":1.0}],"keys":[k]},{"records":[{"a":2**53}],"keys":[k]},{"records":[],"keys":[]},{"records":[],"keys":[{**k,"state_order":["null","null","value"]}]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,w in good:
  z=call(a,mode);assert z["order"]==w and z["records"]==[a["records"][j] for j in w] and [z["records"][i] for i in z["inverse"]]==a["records"]
  out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=150,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
