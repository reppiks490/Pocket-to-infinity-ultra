"""Exact sparse abstract polynomial coverage controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="data.abstract_category_count_coverage_csv"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="48.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def req(a,b,k=None):return dict(categories=k or list(dict.fromkeys([*a,*b])),left=a,right=b)
k=[f"c{i}" for i in range(128)]
good=[req({"a":"0","b":"2","c":None},{"a":"1","b":"1"}),req({"a":True,"b":" ","c":"=literal,雪","d":"0"},{"d":"0"}),req({"a":"1"},{"a":"2"}),req({"a":"0"},{"a":"1"}),req({c:"1" for c in k},{c:"2" for c in k}),req({"a":0.5,"b":0},{"b":None})]
b=good[2]
bad=[dict(b,left={"x":"1"}),dict(b,right=[]),dict(b,categories=["a","a"]),dict(b,categories=["a"]*129),dict(b,left={"a":[1]}),dict(b,left={"a":"x"*129}),dict(b,left={"a":9007199254740992}),dict(b,left={"a":float("inf")}),dict(b,categories=[])]
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 out=[]
 for i,a in enumerate(good):
  r=call(a,m);pos+=1;raw=r["csv"].encode("utf8");assert len(raw)==r["bytes"]<=524288 and hashlib.sha256(raw).hexdigest()==r["sha256"]
  reader=csv.DictReader(io.StringIO(r["csv"],newline=""));rows=list(reader)
  assert reader.fieldnames=="kind scope id side left_state left_raw left_count right_state right_raw right_count left_share right_share count_difference share_difference metric metric_value".split() and len(rows)<=148 and raw.endswith(b"\r\n")
  z=[x for x in rows if x["kind"]=="category"];assert [x["id"] for x in z]==a["categories"]
  if i==0:assert rows[0]["scope"]=="unknown_incomplete" and z[0]["scope"]=="known_subset" and z[0]["left_count"]=="0" and z[0]["share_difference"]=="1/2" and z[2]["right_state"]=="absent" and z[2]["left_raw"]=="json:null" and z[2]["scope"]=="unavailable"
  if i==1:assert [x["left_state"] for x in z]==["invalid","blank","invalid","observed"] and z[2]["left_raw"]=='json:"=literal,雪"' and all(x["scope"]=="unavailable" for x in z)
  if i==2:assert rows[0]["scope"]=="complete" and z[0]["scope"]=="complete" and z[0]["share_difference"]=="0"
  if i==3:assert rows[0]["scope"]=="invalid_zero_total" and z[0]["left_count"]=="0" and z[0]["left_share"]==""
  if i==4:assert len(rows)==148 and len(z)==128 and all(x["scope"]=="complete" and x["share_difference"]=="0" for x in z)
  if i==5:assert z[0]["left_raw"]=="json:0.5" and z[1]["left_raw"]=="json:0" and z[1]["right_raw"]=="json:null"
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":113,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_categories":128,"max_data_rows":148,"result_cap_bytes":524288}))

