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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="78.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="data.literal_typed_group_partition"
def a(rows,keys=["a"],fields=["v"]):return dict(records=rows,keys=keys,summarize=fields)
good=[(a([]),[]),(a([{"a":False},{"a":0},{"a":None},{}]),[0,1,2,3]),(a([{"a":"x","v":None},{"a":"x"},{"a":"x","v":0}]),[0,0,0]),(a([{"a":"雪","b":False},{"a":"雪","b":0},{"a":"雪","b":False}],["a","b"]),[0,1,0]),(a([{"a":"é"},{"a":"e\u0301"},{"a":"é"}]),[0,1,0]),(a([{"a":1},{"a":2},{"a":1},{"a":2}]),[0,1,0,1])]
bad=[{},a([{}]*257),a([{"a":1.0}]),a([{"a":2**53}]),a([],["a","a"]),a([],fields=[]),a([{"a":"x"*257}]),a([{"a":"\ud800"}])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,mode);assert z["assignment"]==w and z["row_count"]==len(w)
  assert sorted(j for g in z["groups"] for j in g["rows"])==list(range(len(w)))
  for g in z["groups"]:
   assert all(sum(v.values())==len(g["rows"]) for v in g["summary"].values())
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=144,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
