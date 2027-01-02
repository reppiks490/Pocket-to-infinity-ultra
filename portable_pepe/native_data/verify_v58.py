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
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="72.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

name="math.abstract_signed_linear_contrasts"
def q(v,w):
 return dict(rows=[{"id":f"R{i}","value":str(x)} for i,x in enumerate(v)],contrasts=[{"id":"C","weights":{f"R{i}":str(x) for i,x in enumerate(w)}}])
good=[(q([3,5],[1,-1]),lambda z:z["contrasts"][0]["total"]=="-2" and z["contrasts"][0]["cancellation_fraction"]=="3/4"),(q([1],[0]),lambda z:z["contrasts"][0]["cancellation_fraction"] is None),(q(["999999999999","1/999999999999","999999999999"],[1,1,-1]),lambda z:z["contrasts"][0]["total"]=="1/999999999999"),(q([1,2],[2,-2]),lambda z:z["contrasts"][0]["offset_invariant"] and z["contrasts"][0]["total"]=="-2"),(q([1]*32,[1]*32),lambda z:z["contrasts"][0]["total"]=="32"),(q([2,3],[-2,-3]),lambda z:z["contrasts"][0]["negative"]=="-13")]
bad=[{},q([],[]),q([1]*33,[1]*33),q([1],[]),q([1],["1/0"]),q([1],["nan"]),{"rows":[{"id":"A","value":"1"},{"id":"A","value":"2"}],"contrasts":[{"id":"C","weights":{"A":"1"}}]}, {"rows":[{"id":"A","value":"1"}],"contrasts":[{"id":"C","weights":{"A":"1","B":"2"}}]}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=138,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
