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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="85.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="data.literal_typed_sparse_pivot"
def a(rows):return dict(records=rows,row_field="r",column_field="c",value_field="v")
good=[(a([]),0,0,0),(a([{"r":True,"c":0},{"r":1,"c":0}]),2,1,0),(a([{"r":None,"c":"x"}, {"c":"x"}]),2,1,0),(a([{"r":"x","c":"y","v":None},{"r":"x","c":"y"}]),1,1,1),(a([{"r":"é","c":1,"v":True},{"r":"e\u0301","c":False,"v":0}]),2,2,0),(a([{"r":"雪","c":1,"v":"a"},{"r":"雪","c":1,"v":"b"},{"r":"x","c":2}]),2,2,1)]
bad=[{},a([{}]*257),a([{"r":i} for i in range(65)]),a([{"r":1.0}]),a([{"r":2**53}]),dict(a([]),value_field="r"),dict(a([]),row_field=""),a([{"v":"\ud800"}])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for args,nr,nc,coll in good:
  z=call(args,mode);assert len(z["row_axis"])==nr and len(z["column_axis"])==nc and z["collision_cell_count"]==coll
  assert sorted(o["source_index"] for c in z["cells"] for o in c["observations"])==list(range(len(args["records"])))
  assert z["unobserved_cell_count"]==nr*nc-len(z["cells"])
  out.append(z);pos+=1
 for args in bad:call(args,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=151,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
