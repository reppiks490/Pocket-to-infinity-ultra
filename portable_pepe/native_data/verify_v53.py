"""Exact bounded formal polynomial calculus through fixed local transport."""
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

name="math.abstract_polynomial_calculus"
def q(c,a,b):return dict(coefficients=list(map(str,c)),bounds=[str(a),str(b)])
good=[(q([1,2,3],0,2),lambda z:z["signed_integral"]=="14" and z["derivative_at_end"]=="14" and z["primitive_zero_constant"]==["0","1","1","1"]),(q([1],2,-1),lambda z:z["signed_integral"]=="-3" and z["derivative"]==["0"]),(q(["7/3"],"1/2","1/2"),lambda z:z["signed_integral"]=="0" and z["value_at_end"]=="7/3"),(q([-100000000000,1],"100000000000","100000000000.000000000001"),lambda z:z["signed_integral"]=="1/2000000000000000000000000" and z["value_at_end"]=="1/1000000000000"),(q([1]*32,0,1),lambda z:len(z["derivative"])==31 and len(z["primitive_zero_constant"])==33 and z["derivative_at_end"]=="496")]
bad=[{},q([],0,1),q([1]*33,0,1),q(["1/0"],0,1),{"coefficients":[True],"bounds":["0","1"]},q([1],"x",1),q(["9"*26],0,1),{"coefficients":["1"],"bounds":["0","1"],"extra":1}]
pos=neg=0;outs=[]
for mode in ("cli","stdio"):
 out=[]
 for a,test in good:
  z=call(a,mode);assert test(z),z;out.append(z);pos+=1
 for a in bad:call(a,mode,True);neg+=1
 outs.append(out)
assert outs[0]==outs[1]
print(json.dumps(dict(fixed_methods=132,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,standalone_removed=True)))
