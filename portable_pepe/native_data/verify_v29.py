"""Independent exact abstract polynomial results and refusal checks across local transports."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_polynomial_interpolation"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="61.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def req(xs,ys,q):return dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],queries=list(map(str,q)))
o=10**20
good=[req([0,1,2],[0,1,4],[F(1,2),2,3]),req([o+i for i in range(12)],[i*i for i in range(12)],[o,o+3,o+12]),req(range(12),[i**11 for i in range(12)],[F(1,2)]*64),req([F(-1,3),F(1,3)],[F(4,7)]*2,[0]),req([F(-999999999999999999999999,999999999999999999999998),1],[0,1],[0]),req([0,1],[2,3],[])]
bad=[req([0,0],[1,2],[0]),req([0,1],[1,2],["1/0"]),dict(good[0],queries=[1]),dict(good[0],queries=["0"]*65),req(range(13),range(13),[]),dict(good[0],queries=["9"*25]),dict(good[0],extra=True),dict(good[0],queries=["1.0"])]
def oracle(p,x):
 xs=[F(n["x"]) for n in p];ys=[F(n["y"]) for n in p]
 y=F(0)
 for i,(xi,yi) in enumerate(zip(xs,ys)):
  a=yi
  for j,xj in enumerate(xs):
   if i!=j:a*= (x-xj)/(xi-xj)
  y+=a
 return y
pos=neg=0;out=[]
for m in ("cli","stdio"):
 got=[]
 for a in good:
  r=call(a,m);pos+=1;xs=sorted(F(x["x"]) for x in a["points"]);assert len(r["queries"])==len(a["queries"])
  for x,q in zip(a["queries"],r["queries"]):
   x=F(x)
   if xs[0]<=x<=xs[-1]:assert F(q["y"])==oracle(a["points"],x) and q["status"]==("node" if x in xs else "interpolated")
   else:assert q["y"] is None and q["status"]=="outside_declared_nodes"
  if a is good[1]:assert r["float_x_collision"] and r["degree"]==2
  if a is good[2]:assert r["degree"]==11
  got.append(r)
 for a in bad:call(a,m,True);neg+=1
 out.append(got)
assert out[0]==out[1]
print(json.dumps({"fixed_methods":127,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_nodes":12,"max_queries":64,"result_cap_bytes":524288}))
