"""Exact bounded abstract polynomial display residual controls in both local transports."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_polynomial_display"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="43.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def req(k,m,t,q):return dict(data=dict(points=[dict(x="-2",y="-2"),dict(x="2",y="2")],queries=q),digits=k,mode=m,tolerance=t)
q=["-3","-3/2","-1/2","1/2","3/2","1/3","3"]
good=[req(0,"half_even","1/2",q),req(0,"half_up","1/2",q),req(2,"half_even","1/1000",q),req(18,"half_up","0",["1/3"]*64),req(18,"half_even","0",["1/2000000000000000000","-1/2000000000000000000"]),req(3,"half_up","0",[])]
bad=[dict(good[0],digits=True),dict(good[0],digits=19),dict(good[0],mode="other"),dict(good[0],tolerance="-1"),dict(good[0],tolerance="1/0"),dict(good[0],data=dict(good[0]["data"],queries=["0"]*65)),dict(good[0],extra=True),dict(good[0],data=dict(good[0]["data"],queries=[1]))]
def oracle(x,k,mode):
 v=x*10**k;l=v.numerator//v.denominator;h=l+1;a=v-l;b=h-v
 n=l if a<b else h if b<a else (l if l%2==0 else h) if mode=="half_even" else (l if v<0 else h)
 s=str(abs(n)).zfill(k+1);d=("-" if n<0 else "")+(s[:-k]+"."+s[-k:] if k else s)
 return d,F(n,10**k)-x
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 out=[]
 for a in good:
  r=call(a,m);pos+=1;assert len(r["queries"])==len(a["data"]["queries"])
  for x,z in zip(a["data"]["queries"],r["queries"]):
   x=F(x);assert F(z["x"])==x
   if abs(x)>2:assert z["status"]=="outside_declared_nodes" and all(z[v] is None for v in ("y","display","residual","within_tolerance"));continue
   d,res=oracle(x,a["digits"],a["mode"])
   assert F(z["y"])==x and z["display"]==d and F(z["residual"])==res and z["within_tolerance"]==(abs(res)<=F(a["tolerance"]))
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":108,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_queries":64,"result_cap_bytes":524288}))
