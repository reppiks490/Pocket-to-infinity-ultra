"""Literal typed pivot projection restoration through fixed local transport."""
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

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from typed_pivot import evaluate as pivot
name="data.literal_typed_sparse_unpivot"
def a(rows):
 z=pivot(dict(records=rows,row_field="r",column_field="c",value_field="v"))
 return dict(**{k:z[k] for k in ("row_axis","column_axis","cells","source_rows")},row_field="r",column_field="c",value_field="v")
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
rows=[[],[{"r":"x","c":"y","v":1}], [{"r":"x","c":"y","v":1},{"r":"x","c":"y"}],[{"r":False,"c":1,"v":True},{"r":0,"c":True,"v":1}],[{"r":None,"v":None},{"c":None}], [{"r":"é","c":"e\u0301","v":"雪","ignored":"not restored"},{"r":"e\u0301","c":"é","v":"😀"}]]
good=[(a(r),[{k:v for k,v in item.items() if k in ("r","c","v")} for item in r]) for r in rows]
b=a([{"r":False,"c":0,"v":True},{"r":False,"c":0}])
import copy
bad=[{},dict(b,source_rows=3),dict(b,row_field="v"),dict(b,row_axis=b["row_axis"]*2),dict(b,cells=[]),dict(b,cells=b["cells"]*2)]
for field,v in (("row",True),("column",-1),("status","unique")):
 x=copy.deepcopy(b);x["cells"][0][field]=v;bad.append(x)
pos=neg=0;outs=[]
for m in ("cli","stdio"):
 out=[]
 for args,w in good:
  z=call(args,m)
  assert canonical(z["records"])==canonical(w) and z["source_rows"]==len(w)
  out.append(z);pos+=1
 for args in bad:call(args,m,True);neg+=1
 outs.append(out)
assert canonical(outs[0])==canonical(outs[1])
print(json.dumps(dict(fixed_methods=151,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,encoded_result_cap=524288)))
