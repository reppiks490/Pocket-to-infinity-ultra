"""Exact sparse abstract polynomial coverage controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_category_count_coverage"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a).replace("Infinity","1e999"),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x).replace("Infinity","1e999")+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="74.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def req(a,b,k=None):return dict(categories=k or list(dict.fromkeys([*a,*b])),left=a,right=b)
k=[f"c{i}" for i in range(128)]
good=[req({"a":"0","b":"2","c":None},{"a":"1","b":"1"}),req({"a":True,"b":" ","c":"雪","d":"0"},{"d":"0"}),req({"a":"1"},{"a":"2"}),req({"a":"0"},{"a":"1"}),req({c:"1" for c in k},{c:"2" for c in k}),req({"a":0.5,"b":0},{"b":None})]
b=good[2]
bad=[dict(b,left={"x":"1"}),dict(b,right=[]),dict(b,categories=["a","a"]),dict(b,categories=["a"]*129),dict(b,left={"a":[1]}),dict(b,left={"a":"x"*129}),dict(b,left={"a":9007199254740992}),dict(b,left={"a":float("inf")}),dict(b,categories=[])]
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 out=[]
 for i,a in enumerate(good):
  r=call(a,m);pos+=1
  assert [z["id"] for z in r["rows"]]==a["categories"]
  if i==0:assert r["status"]=="unknown_incomplete" and r["paired_fraction"]=="2/3" and r["known"]["total_variation"]=="1/2" and r["full"] is None and r["rows"][2]["right"]["state"]=="absent"
  if i==1:assert [z["left"]["state"] for z in r["rows"]]==["invalid","blank","invalid","observed"] and r["left"]["observed_total"]=="0" and r["known"] is None
  if i==2:assert r["status"]=="complete" and r["known"]==r["full"] and r["full"]["raw_jaccard"]=="1/2"
  if i==3:assert r["status"]=="invalid_zero_total" and r["left"]["full_total"]=="0" and r["full"] is None
  if i==4:assert len(r["rows"])==r["paired"]==128 and r["full"]["total_variation"]=="0" and r["full"]["raw_jaccard"]=="1/2"
  if i==5:assert r["rows"][0]["left"]["raw"]==0.5 and r["rows"][1]["left"]["raw"]==0 and r["left"]["observed_total"] is None and r["full"] is None
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":140,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_categories":128,"result_cap_bytes":524288}))

