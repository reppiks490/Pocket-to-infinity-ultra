"""Independent v60 maximum fixed native representability operation."""
import json,sys,subprocess,pathlib,random,hashlib
from fractions import Fraction
from decimal import Decimal,localcontext
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="math.abstract_decimal_representability"
rng=random.Random(6003)
cases=[
 (["1/549755813888","1/999999999999","0","-0"]*32,39),
 ([f"{i}/8" for i in range(-64,64)],3),
 ([f"{i}/125" for i in range(-64,64)],2),
 ([f"{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,10**12)}" for _ in range(128)],40),
 (["999999999999.999999999999","-999999999999.999999999999"]*64,12),
 ([f"{i}/3" for i in range(-64,64)],0)]
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="60.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def fields(x):
 if isinstance(x,dict):return sum(fields(y) for y in x.values())
 if isinstance(x,list):return sum(fields(y) for y in x)
 return 1
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 results=[]
 for values,places in cases:
  z=call({"values":values,"places":places},mode)
  fits=term=0
  for i,(raw,r) in enumerate(zip(values,z["records"])):
   f=Fraction(raw);n=f.denominator
   scale=next((s for s in range(41) if (10**s)%n==0),None)
   with localcontext() as ctx:
    ctx.prec=110
    dec=format(Decimal(f.numerator)/Decimal(n),f".{scale}f") if scale is not None else None
   assert r['raw']==raw and r['index']==i and r['exact']==str(f) and r['denominator']==str(n)
   assert r['decimal']==dec and r['minimum_places']==scale
   assert r['terminates']==(scale is not None) and r['fits_places']==(scale is not None and scale<=places)
   assert 2**r['power_two']*5**r['power_five']*int(r['residual_denominator'])==n
   assert int(r['residual_denominator'])%2 and int(r['residual_denominator'])%5
   fits+=r['fits_places'];term+=r['terminates'];checks+=10
  assert z['count']==len(values)==len(z['records']) and z['places']==places and z['fits_count']==fits and z['terminating_count']==term;checks+=4
  positive+=1;results.append(z)
 for x in ({"values":["1"]*129,"places":0},{"values":["1/0"],"places":0},{"values":["1"],"places":True},{"values":["1"],"places":41},{"values":[1],"places":0},{"values":["1e3"],"places":0}):call(x,mode,True);negative+=1
 receipts.append(results)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_field_checks=checks,records_per_case=128,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":")).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
