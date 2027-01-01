"""Fresh process v61 abstract pair tolerance at full bounded size."""
import json,sys,subprocess,pathlib,random,hashlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_reference_pair_tolerance"
rng=random.Random(6103)
cases=[
 ([("100","101"),("100","101.000000000001")]*64,"0.1","0.01"),
 ([("0","-1/10"),("0","0.100000000001")]*64,"0.1","0.1"),
 ([(str(-i),str(-i-1)) for i in range(1,129)],"0","0.01"),
 ([("999999999999","999999999998.999999999999")]*128,"0","0"),
 ([(f"{rng.randrange(-10**11,10**11)}/{rng.randrange(1,10**8)}",f"{rng.randrange(-10**11,10**11)}/{rng.randrange(1,10**8)}") for _ in range(128)],"1/3","1/11"),
 ([("1","1.5"),("-1","-1.5")]*64,"0.5","0.5")]
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="61.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1
positive=negative=checks=0;receipts=[]
def q(v,a="0",r="0"):return {"pairs":[{"reference":x,"candidate":y} for x,y in v],"absolute":a,"relative":r}
for mode in ("cli","stdio"):
 results=[]
 for pairs,a,r in cases:
  z=call(q(pairs,a,r),mode);a,r=F(a),F(r)
  passes=0;largest=F(0)
  for index,((u,v),record) in enumerate(zip(pairs,z["records"])):
   u,v=F(u),F(v)
   alo,ahi=u-a,u+a;rlim=r*abs(u);rlo,rhi=u-rlim,u+rlim
   absolute_pass=alo<=v<=ahi;relative_pass=rlo<=v<=rhi
   lo=min(alo,rlo);hi=max(ahi,rhi)
   within=lo<=v<=hi;limit=hi-u
   d=v-u;err=abs(d)
   e=dict(index=index,reference=str(u),candidate=str(v),signed_error=str(d),abs_error=str(err),relative_error=str(err/abs(u)) if u else None,absolute_limit=str(a),relative_limit=str(rlim),limit=str(limit),margin=str(min(hi-v,v-lo)),within=within,absolute_pass=absolute_pass,relative_pass=relative_pass,governing="absolute" if ahi>rhi else "relative" if ahi<rhi else "both")
   assert e==record,(e,record)
   checks+=len(e);passes+=within;largest=max(largest,err)
  assert z["count"]==len(pairs)==len(z["records"]) and z["passed"]==passes and z["failed"]==len(pairs)-passes and z["max_abs_error"]==str(largest) and z["pass_fraction"]==str(F(passes,len(pairs)));checks+=5
  positive+=1;results.append(z)
 for x in (q([("0","0")]*129),q([("1","2")],"-1","0"),q([("1","2")],"0","-1"),q([("1/0","0")]),q([("1",False)]),q([])):call(x,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,records_per_case=128,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
