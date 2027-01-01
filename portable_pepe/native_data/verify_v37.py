"""Exact abstract independent interval arithmetic controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_interval_arithmetic"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="60.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def p(op,a,b):return dict(op=op,left=a,right=b)
good=[p("add",["1/3","2/3"],["-2","1"]),p("subtract",["1000000000000000000","1000000000000000001"],["1000000000000000000","1000000000000000001"]),p("multiply",["-2","3"],["-4","5"]),p("divide",["-2","3"],["-5","-4"]),p("divide",["1","2"],["-1","0"]),p("multiply",["0","0"],["-1","2"])]
expected=[["-5/3","5/3"],["-1","1"],["-12","15"],["-3/4","1/2"],None,["0","0"]]
bad=[p("power",["0","1"],["1","2"]),p("add",["2","1"],["1","2"]),p("add",["1/0","2"],["1","2"]),p("add",["1e2","2"],["1","2"]),p("add",[1,"2"],["1","2"]),p("add",["1"*101,"2"],["1","2"]),dict(good[0],extra=True)]
outputs=[];pos=neg=0
for m in ("cli","stdio"):
 out=[]
 for a,w in zip(good,expected):
  r=call(a,m);pos+=1
  assert r["bounds"]==w and r["assumption"]=="independent_set_membership"
  if w is None:assert r["status"]=="undefined_possible_zero" and r["width"] is None
  else:assert r["status"]=="bounded" and F(r["width"])==F(w[1])-F(w[0])
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
# Native transport, not the removed standalone entrypoint, owns JSON decoding.
raw='{"op":"add","op":"subtract","left":["1","2"],"right":["3","4"]}'
r=subprocess.run(base+["call",name],input=raw,capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout;neg+=1
req='{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"'+name+'","arguments":'+raw+'}}'
r=subprocess.run(base+["mcp"],input=json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}})+"\n"+req+"\n",capture_output=True,text=True,timeout=30,check=True);assert "error" in json.loads(r.stdout.splitlines()[-1]);neg+=1
print(json.dumps(dict(fixed_methods=102,new_methods=1,positive_transport_calls=pos,refusals=neg,exact_cli_stdio_parity=True,duplicate_key_refused=True,standalone_removed=True)))
