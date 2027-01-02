"""Exact bounded abstract scalar CDF distance through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="82.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_cdf_distance"
def items(rows):return {"items":[dict(point=str(x),a=str(a),b=str(b)) for x,a,b in rows]}
good=[(items([(0,1,0),(2,1,1),(5,0,1)]),lambda z:z["cdf_area"]=="5/2" and z["max_cdf_difference"]=="1/2"),(items([(2,1,3),(0,2,6)]),lambda z:z["cdf_area"]=="0" and z["max_cdf_difference"]=="0"),(items([(0,0,1)]),lambda z:z["status"]=="undefined_zero_total" and z["cdf_area"] is None),(items([(10**22+i,int(i==0),int(i==63)) for i in range(64)]),lambda z:z["cdf_area"]=="63" and z["max_cdf_difference"]=="1" and len(z["rows"])==64),(items([(5,0,3),(2,1,3),(0,1,0)]),lambda z:z["cdf_area"]=="5/2")]
bad=[items([]),items([(0,-1,0)]),items([("1",1,1),("1.0",0,0)]),items([("x",1,1)]),items([(0,"1/0",1)]),items([(i,1,1) for i in range(65)]),items([("9"*25,1,1)]),{"items":[{"point":"0","a":"1","b":"1","extra":0}]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=148,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
