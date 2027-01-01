"""Independent fictional craft-supply pack arithmetic (no ordering)."""
import json,hashlib,random,subprocess,sys
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from pack_plan import plan,parse
assert hashlib.sha256((root/"pack_plan.py").read_bytes()).hexdigest()=="2544ae70829cc7c0a1c5a89bec803637ad3dfb02193335b938452226ce59752d"
r=random.Random(664);cases=[]
def req(p,s,z,n):return dict(per_batch=p,available=s,pack_size=z,batches=n)
cases.extend([req("0.300000000000000000000000000001","0","0.1",1),req("0","1","0.3",0),req("0.3","0","0.1",1),req("999999999999999999999999999999","0","0.000000000000000000000000000001",100000)])
for i in range(1024):
 cases.append(req(str(Decimal(r.randrange(0,10001))/100),str(Decimal(r.randrange(0,10001))/100),str(Decimal(r.randrange(1,1001))/100),r.randrange(0,51)))
for a in cases:
 need=F(a["per_batch"])*a["batches"];stock=F(a["available"]);size=F(a["pack_size"])
 x=plan(a);p=x["packs"]
 assert type(p) is int and p>=0
 assert stock+p*size>=need and (p==0 or stock+(p-1)*size<need)
 assert F(x["required"])==need and F(x["available"])==stock and F(x["shortfall"])==max(0,need-stock) and F(x["pack_size"])==size and F(x["pack_quantity"])==p*size and F(x["remaining"])==stock+p*size-need
bad=[req("-1","0","1",1),req("1","-1","1",1),req("1","0","0",1),req("1","0","1",True),req("1","0","1",-1),req("1","0","1",100001),req("01","0","1",1),req("1e2","0","1",1),req(1,"0","1",1),req("1","0","0."+"1"*31,1)]
for a in bad:
 try:plan(a)
 except ValueError:pass
 else:raise AssertionError(a)
for s in ('{"x":1,"x":2}','NaN',' '*500001):
 try:parse(s)
 except ValueError:pass
 else:raise AssertionError("parser")
run=subprocess.run([sys.executable,"-B",str(root/"pack_plan.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True)
assert json.loads(run.stdout)==json.loads((root/"example.expected.json").read_bytes())
print(json.dumps({"source_pr":664,"head":"a53397d5e5e90fef17d64b3754f47d0ee2b522ea","positive":len(cases),"refusals":len(bad)+3,"exact_minimality":True,"cli_exact":True,"source_sha256":hashlib.sha256((root/"pack_plan.py").read_bytes()).hexdigest(),"scope":"fictional ordinary craft-supply quantities only, no actual purchase"}))
