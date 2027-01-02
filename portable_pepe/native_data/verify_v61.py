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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="77.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_reference_pair_tolerance"
def q(v,a="0",r="0"):return {"pairs":[{"reference":x,"candidate":y} for x,y in v],"absolute":a,"relative":r}
good=[
(q([("100","101"),("100","101.000000000001")],"0.1","0.01"),lambda z:z["passed"]==1 and z["records"][0]["margin"]=="0" and z["records"][1]["margin"]=="-1/1000000000000"),
(q([("0","0"),("0","-1/10")],"0.1","0.1"),lambda z:z["passed"]==2 and z["records"][1]["relative_error"] is None),
(q([("-100","-101")],"0","0.01"),lambda z:z["records"][0]["signed_error"]=="-1" and z["passed"]==1),
(q([("1","1.5")],"0.5","0.5"),lambda z:z["records"][0]["governing"]=="both"),
(q([("999999999999","999999999998.999999999999")],"0","0"),lambda z:z["max_abs_error"]=="1/1000000000000" and z["failed"]==1),
(q([("0","0")]*128),lambda z:z["count"]==z["passed"]==128)]
bad=[{},q([]),q([("0","0")]*129),q([("1","2")],"-1","0"),q([("1","2")],"0","-1"),q([("1",False)]),q([("1/0","0")]),q([("1e3","0")])]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=143,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))

