"""Independent native v22 coverage workload across five ordinary dimensions."""
import pathlib,sys,json,subprocess
from fractions import Fraction as F
from collections import Counter
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
def call(n,a,m,refused=False):
 if m=="cli":
  p=subprocess.run(BASE+["call",n],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if refused:assert p.returncode!=0 and not p.stdout;return
  assert p.returncode==0,p.stderr;return json.loads(p.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
 p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,res=map(json.loads,p.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="22.0.0"
 if refused:assert res["error"]["code"]==-32602;return
 return json.loads(res["result"]["content"][0]["text"])
S="science.paired_ordinary_unit_compare";C="science.paired_unit_coverage"
def q(v,u):return {"value":str(v),"unit":u}
configs=[("length","in","mm",F("0.0254"),F("0.001"),F(0),F(0)),("mass","g","kg",F("0.001"),F(1),F(0),F(0)),("duration","min","h",F(60),F(3600),F(0),F(0)),("temperature_absolute","degF","degC",F(5,9),F(1),F("459.67")*5/9,F("273.15")),("temperature_difference","dF","dC",F(5,9),F(1),F(0),F(0))]
results=[];pos=neg=0;compared=0
for m in ("cli","stdio"):
 allresults=[]
 for d,u,v,fu,fv,ou,ov in configs:
  pairs=[];expected=[]
  for i in range(500):
   b,c=i%60+1,i%31+2
   p={"id":f"R{i:03}","before":q(b,u),"after":q(c,v)}
   x,y=b*fu+ou,c*fv+ov;state="valid"
   if i%10==0:del p["after"];y=None;state="not_supplied"
   elif i%10==1:p["after"]=None;y=None;state="reported_null"
   elif i%10==2:p["after"]=q(c,"wrong");y=None;state="invalid"
   pairs.append(p);expected.append((x,y,state))
  a={"dimension":d,"pairs":list(reversed(pairs))}
  r=call(C,a,m);pos+=1;assert len(r["rows"])==500
  diffs=[y-x for x,y,s in expected if s=="valid"];assert len(diffs)==350
  for i,(row,(x,y,state)) in enumerate(zip(r["rows"],expected)):
   assert row["id"]==f"R{i:03}" and F(row["before_exact"])==x and row["after_state"]==state
   assert row["after_exact"]==(str(y) if y is not None else None)
   assert row["delta_exact"]==(str(y-x) if y is not None else None)
  z=r["summary"];assert z["comparable_fraction"]=="7/10" and z["comparable"]==350
  assert F(z["delta_sum_exact"])==sum(diffs,F(0)) and F(z["mean_delta_exact"])==sum(diffs,F(0))/350
  direct=call(S,dict(dimension=d,before=pairs[3]["before"],after=pairs[3]["after"]),m);pos+=1;assert direct["delta_exact"]==str(expected[3][1]-expected[3][0])
  call(C,dict(a,pairs=pairs+[{"id":"X"}]),m,True);neg+=1
  call(S,dict(dimension=d,before=q("1","wrong"),after=q("1",v)),m,True);neg+=1
  allresults.append([r,direct]);compared+=len(diffs)
 results.append(allresults)
assert results[0]==results[1]
print(json.dumps({"dimensions":5,"pairs_per_dimension":500,"comparable_per_dimension":350,"rows_per_transport":2500,"matched_per_transport":1750,"positive":pos,"refusals":neg,"exact_transport_parity":True}))
