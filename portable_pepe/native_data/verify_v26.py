"""Native v26 exact ordinary craft-supply arithmetic local transport checks."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
N="math.ordinary_craft_pack_count"
def call(a,m,bad=False):
 if m=="cli":
  r=subprocess.run(BASE+["call",N],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":N,"arguments":a}}]
 r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,z=map(json.loads,r.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="72.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def a(p,b,s,z):return dict(per_batch=p,batches=b,available=s,pack_size=z)
cases=[a("2.5",2,"0.4","0.3"),a("0.300000000000000000000000000001",1,"0","0.1"),a("0.3",1,"0","0.1"),a("0.2",1,"1","0.5"),a("1",0,"0","0.3"),a("9007199254740991",1,"0","1")]
bad=[a("9007199254740992",1,"0","1"),a("1",1,"0","0"),a("-1",1,"0","1"),a("1",True,"0","1"),a("1",100001,"0","1"),a("1e1",1,"0","1"),a("1",1,-1,"1"),a("1",1,"0","0."+"1"*31)]
pos=neg=0;both=[]
for m in ("cli","stdio"):
 got=[]
 for v in cases:
  x=call(v,m);pos+=1
  need=F(v["per_batch"])*v["batches"];stock=F(v["available"]);size=F(v["pack_size"]);p=x["packs"]
  assert type(p) is int and 0<=p<=9007199254740991
  assert stock+p*size>=need and (p==0 or stock+(p-1)*size<need)
  assert F(x["required"])==need and F(x["shortfall"])==max(0,need-stock) and F(x["remaining"])==stock+p*size-need and F(x["pack_quantity"])==p*size
  got.append(x)
 for v in bad:call(v,m,True);neg+=1
 both.append(got)
assert both[0]==both[1]
print(json.dumps({"fixed_methods":138,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"integer_cap":9007199254740991}))

