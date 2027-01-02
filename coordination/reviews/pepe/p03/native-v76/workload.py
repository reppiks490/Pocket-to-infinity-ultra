"""Independent native v76 partition invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.literal_typed_group_partition"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="76.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(1599);pool=[None,False,0,True,1,"1","雪","é","e\u0301",""]
def args(rows):return dict(records=rows,keys=["a","b"],summarize=["v"])
cases=[]
for i in range(12):
 rows=[{k:rng.choice(pool) for k in ("a","b","v") if rng.randrange(4)} for j in range(24+i)]
 cases.append(rows)
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for rows in cases:
  a=call(args(rows),mode);b=call(args(rows+rows),mode)
  assert b["group_count"]==a["group_count"];assert b["assignment"]==a["assignment"]*2
  for g,h in zip(a["groups"],b["groups"]):
   assert g["key"]==h["key"];assert h["rows"]==g["rows"]+[j+len(rows) for j in g["rows"]]
   assert h["summary"]=={k:{t:2*v for t,v in z.items()} for k,z in g["summary"].items()};checks+=3
  positive+=2;checks+=2;out.extend([a,b])
 for a in ({},args([{}]*257),args([{"a":1.0}]),dict(args([]),keys=[]),dict(args([]),summarize=["v","v"]),args([{"a":2**53}])):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
