"""Independent native v83 typed pivot restoration invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.literal_typed_sparse_unpivot"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="83.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])

sys.path.insert(0,str(pathlib.Path(sys.argv[1]).resolve().parent))
from typed_pivot import evaluate as pivot
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"))
rng=random.Random(1630);pool=[None,False,True,0,1,-1,9007199254740991,"0","true","é","e\u0301","雪",""]
def a(rows):
 z=pivot(dict(records=rows,row_field="r",column_field="c",value_field="v"));return dict(**{k:z[k] for k in ("row_axis","column_axis","cells","source_rows")},row_field="r",column_field="c",value_field="v")
cases=[]
for i in range(12):
 rows=[{k:rng.choice(pool) for k in ("r","c","v","other") if rng.randrange(4)} for j in range(40+i*15)]
 q=a(rows);w=json.loads(json.dumps(q));nx=len(w["row_axis"]);ny=len(w["column_axis"]);w["row_axis"].reverse();w["column_axis"].reverse()
 for c in w["cells"]:c["row"]=nx-1-c["row"];c["column"]=ny-1-c["column"];c["observations"].reverse()
 w["cells"].reverse();expected=[{k:v for k,v in row.items() if k!="other"} for row in rows];cases.append((q,w,expected))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for q,w,expected in cases:
  for args in (q,w):
   z=call(args,mode);assert z["source_rows"]==len(expected);checks+=1
   for x,y in zip(z["records"],expected):assert enc(x)==enc(y);checks+=1
   assert len(z["records"])==len(expected);checks+=1;positive+=1;out.append(z)
 b=a([{"r":False,"c":0,"v":True},{"r":False,"c":0}])
 for x in ({},dict(b,source_rows=1),dict(b,row_field="v"),dict(b,row_axis=b["row_axis"]*2),dict(b,cells=[]),dict(b,cells=b["cells"]*2)):
  call(x,mode,True);negative+=1
 receipts.append(out)
assert enc(receipts[0])==enc(receipts[1])
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(enc(receipts[0]).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
