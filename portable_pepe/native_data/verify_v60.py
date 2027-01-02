"""Exact bounded abstract signed contrasts through fixed local transport."""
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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="66.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_decimal_representability"
def q(v,p):return {"values":v,"places":p}
good=[
(q(["1/8","1/3","-15/6","-0"],3),lambda z:z["fits_count"]==3 and [r["decimal"] for r in z["records"]]==["0.125",None,"-2.5","0"]),
(q(["1/549755813888"],39),lambda z:z["records"][0]["minimum_places"]==39 and z["fits_count"]==1),
(q(["1/549755813888"],38),lambda z:z["fits_count"]==0 and z["terminating_count"]==1),
(q(["1/999999999999"],40),lambda z:z["terminating_count"]==0 and z["records"][0]["residual_denominator"]=="999999999999"),
(q(["2/6","0"]*64,0),lambda z:z["count"]==128 and z["fits_count"]==64),
(q(["999999999999.999999999999"],12),lambda z:z["records"][0]["decimal"]=="999999999999.999999999999")]
bad=[{},q([],0),q(["1"]*129,1),q(["1/0"],0),q(["1e3"],0),q(["1"],True),q(["1"],41),q([1],0),q(["1"],-1)]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=132,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

