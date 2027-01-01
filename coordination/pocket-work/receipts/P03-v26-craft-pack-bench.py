"""Native v26 fictional craft arithmetic benchmark, exact integer/rational oracle."""
import pathlib,sys,json,subprocess,random
from fractions import Fraction as F
from decimal import Decimal
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
N="math.ordinary_craft_pack_count"
def req(a,b,c,d):return dict(per_batch=a,batches=b,available=c,pack_size=d)
rng=random.Random(26)
cases=[req("0.300000000000000000000000000001",1,"0","0.1"),req("9007199254740991",1,"0","1"),req("0",0,"2.5","1")]
for i in range(61):cases.append(req(str(Decimal(rng.randrange(0,5001))/100),rng.randrange(0,30),str(Decimal(rng.randrange(0,5001))/100),str(Decimal(rng.randrange(1,1001))/100)))
bad=[req("9007199254740992",1,"0","1"),req("1",1,"0","0"),req("1",True,"0","1"),req("0.001",1,"-1","1")]
def oracle(a):
 n=F(a["per_batch"])*a["batches"];s=F(a["available"]);z=F(a["pack_size"]);short=max(0,n-s);p=0
 if short:
  q=short/z;p=-(-q.numerator//q.denominator)
 return {"required":str(n),"available":str(s),"pack_size":str(z),"shortfall":str(short),"packs":p,"pack_quantity":str(p*z),"remaining":str(s+p*z-n),"rounding":"ceiling_whole_packs"}
out=[];pos=neg=0
for a in cases:
 r=subprocess.run(BASE+["call",N],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);assert x==oracle(a);out.append(x);pos+=1
for a in bad:
 r=subprocess.run(BASE+["call",N],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout;neg+=1
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]
for i,a in enumerate(cases+bad,2):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":N,"arguments":a}})
r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=60,check=True);replies=list(map(json.loads,r.stdout.splitlines()))
assert replies[0]["result"]["serverInfo"]["version"]=="26.0.0" and len(replies)==1+len(cases)+len(bad)
for i,z in enumerate(replies[1:]):
 if i<len(cases):assert json.loads(z["result"]["content"][0]["text"])==out[i]==oracle(cases[i]);pos+=1
 else:assert z["error"]["code"]==-32602;neg+=1
print(json.dumps({"workloads":len(cases),"exact_fields":pos*8,"positive":pos,"refusals":neg,"exact_transport_parity":True}))
