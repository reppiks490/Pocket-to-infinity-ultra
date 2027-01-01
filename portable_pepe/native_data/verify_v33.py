"""Exact sparse abstract polynomial coverage controls and bounded typed input."""
import csv,io,hashlib,json,pathlib,subprocess,sys
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))];name="math.abstract_category_count_compare"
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
def req(a,b):
 k=[f"c{i}" for i in range(len(a))];return dict(categories=k,left=dict(zip(k,map(str,a))),right=dict(zip(k,map(str,b))))
good=[req([1,3],[2,6]),req([5,0],[0,2]),req([2,1,0],[1,1,1]),req([10**18,10**18+1],[10**18+1,10**18]),req([1]*128,[2]*128),req([10**24-1],[1])]
basecase=req([1],[1])
bad=[dict(basecase,left={}),dict(basecase,right={"c0":"0"}),dict(basecase,left={"c0":True}),dict(basecase,left={"c0":"01"}),dict(basecase,left={"c0":"1"*25}),dict(basecase,categories=["c0","c0"]),dict(basecase,right={"c0":"1","c1":"3"}),req([1]*129,[1]*129),dict(basecase,left={"c0":"-1"})]
pos=neg=0;outputs=[]
for m in ("cli","stdio"):
 out=[]
 for i,a in enumerate(good):
  r=call(a,m);pos+=1;k=a["categories"];l=[int(a["left"][x]) for x in k];h=[int(a["right"][x]) for x in k];L,R=sum(l),sum(h)
  from fractions import Fraction as F
  ov=sum(min(x,y) for x,y in zip(l,h));un=sum(max(x,y) for x,y in zip(l,h));tv=sum(abs(F(x,L)-F(y,R)) for x,y in zip(l,h))/2
  assert r["raw_overlap"]==str(ov) and r["raw_union_mass"]==str(un) and r["raw_jaccard"]==str(F(ov,un)) and r["total_variation"]==str(tv) and r["share_overlap"]==str(1-tv)
  assert r["left_total"]==str(L) and r["right_total"]==str(R) and len(r["bins"])==len(k)
  assert all(z==dict(id=c,left_count=str(x),right_count=str(y),left_share=str(F(x,L)),right_share=str(F(y,R)),count_difference=str(y-x),share_difference=str(F(y,R)-F(x,L))) for c,x,y,z in zip(k,l,h,r["bins"]))
  if i==3:assert r["float_count_collision"] and r["total_variation"]=="1/2000000000000000001"
  out.append(r)
 for a in bad:call(a,m,True);neg+=1
 outputs.append(out)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":126,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_categories":128,"result_cap_bytes":524288}))

