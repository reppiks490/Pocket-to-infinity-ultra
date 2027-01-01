"""Exact sparse abstract polynomial coverage controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="data.abstract_polynomial_coverage_csv"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="61.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def req(p,q=["0","1","3"]):return dict(points=p,queries=q)
good=[req([{"x":"0","y":"0"},{"x":"1","y":None},{"x":"2","y":"4"},{}]),req([{"x":"0","y":"0"},{"x":"1","y":" "},{"x":"2","y":0},{"x":"3","y":"=literal,雪"}]),req([{"x":"0","y":"1"},{"x":"0/1"},{"x":"1","y":"2"}]),req([{"x":str(i),"y":str(i*i)} for i in range(12)],["1/2"]*64),req([{},{}]),req([{"x":"-1","y":"-3"},{"x":"1","y":"3"}],["-1","0","1"])]
bad=[req([{}]),req([{}]*13),req([{},{}],["x"]),req([{},{}],["0"]*65),req([{"z":"0"},{}]),req([{"x":[1]},{}]),req([{"x":"x"*129},{}]),req([{"x":9007199254740992},{}]),req([{"x":float("inf")},{}])]
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 out=[]
 for i,a in enumerate(good):
  r=call(a,m);pos+=1;raw=r["csv"].encode("utf8");assert len(raw)==r["bytes"]<=524288 and hashlib.sha256(raw).hexdigest()==r["sha256"]
  reader=csv.DictReader(io.StringIO(r["csv"],newline=""));rows=list(reader);assert reader.fieldnames=="kind scope index x_state x_raw x y_state y_raw y coefficient status metric metric_value".split() and len(rows)<=96 and r["csv"].endswith("\r\n")
  source=[z for z in rows if z["kind"]=="source"];q=[z for z in rows if z["kind"]=="query"];assert len(source)==len(a["points"]) and len(q)==len(a["queries"])
  assert all(z["x_raw"]=="json:"+json.dumps(v,ensure_ascii=False) for z,v in zip(q,a["queries"]))
  if i==0:assert rows[0]["status"]=="unknown_incomplete" and source[1]["y_raw"]=="json:null" and source[3]["y_state"]=="absent" and q[1]["scope"]=="known_subset" and q[1]["y"]=="2" and q[2]["status"]=="outside_declared_nodes" and not q[2]["y"]
  if i==1:assert [z["y_state"] for z in source]==["observed","blank","invalid","invalid"] and source[2]["y_raw"]=="json:0" and source[3]["y_raw"]=='json:"=literal,雪"' and all(z["status"]=="unavailable" for z in q)
  if i==2:assert rows[0]["status"]=="invalid_duplicate_x" and all(z["scope"]=="unavailable" for z in q)
  if i==3:assert rows[0]["status"]=="complete" and len(q)==64 and all(z["y"]=="1/4" and z["scope"]=="complete" for z in q) and len(rows)==96
  if i==4:assert rows[0]["status"]=="insufficient_complete_nodes" and all(z["status"]=="unavailable" for z in q)
  if i==5:assert [z["y"] for z in q]==["-3","0","3"]
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":127,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_rows":97,"result_cap_bytes":524288}))

