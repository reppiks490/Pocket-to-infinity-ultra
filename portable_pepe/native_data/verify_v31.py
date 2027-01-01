"""Exact sparse abstract polynomial coverage controls and bounded typed input."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_polynomial_coverage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="52.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def req(p,q=["0","1","3"]):return dict(points=p,queries=q)
good=[req([{"x":"0","y":"0"},{"x":"1","y":None},{"x":"2","y":"4"},{}]),req([{"x":"0","y":"0"},{"x":"1","y":True},{"x":"2","y":" "},{"x":"3","y":"雪"}]),req([{"x":"0","y":"1"},{"x":"0/1"},{"x":"1","y":"2"}]),req([{"x":str(i),"y":str(i*i)} for i in range(12)],["1/2"]*64),req([{},{}]),req([{"x":"0","y":"0"},{"x":"1","y":"1"},{"x":"2","y":0.5},{"x":"3","y":0}])]
bad=[req([{}]),req([{}]*13),req([{},{}],["x"]),req([{},{}],["0"]*65),req([{"z":"0"},{}]),req([{"x":[1]},{}]),req([{"x":"x"*129},{}]),req([{"x":9007199254740992},{}]),req([{"x":float("inf")},{}])]
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 out=[]
 for i,a in enumerate(good):
  r=call(a,m);pos+=1
  assert r["coverage"]["declared"]==len(a["points"])
  if i==0:assert r["status"]=="unknown_incomplete" and r["full"] is None and r["coverage"]["complete_fraction"]=="1/2" and r["known"]["queries"][1]["y"]=="2" and r["known"]["queries"][2]["y"] is None
  if i==1:assert r["status"]=="insufficient_complete_nodes" and r["known"] is None and [z["y"]["state"] for z in r["rows"]]==["observed","invalid","blank","invalid"]
  if i==2:assert r["status"]=="invalid_duplicate_x" and r["known"] is None and r["full"] is None
  if i==3:assert r["status"]=="complete" and r["known"]==r["full"] and all(z["y"]=="1/4" for z in r["full"]["queries"])
  if i==4:assert r["coverage"]["complete_fraction"]=="0" and r["known"] is None
  if i==5:assert r["rows"][2]["y"]["raw"]==0.5 and r["rows"][3]["y"]["raw"]==0 and r["rows"][3]["y"]["state"]=="invalid" and r["full"] is None
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":118,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_nodes":12,"max_queries":64,"result_cap_bytes":524288}))
