"""Independent native v81 partition invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="research.literal_bibliography_reference_coverage"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="81.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(1622)
def a(g,roots):return dict(records=[dict(id=k,references=v) for k,v in g.items()],roots=roots)
cases=[]
for i in range(12):
 ids=[str(j) for j in range(10+i)];allids=ids+["absent"]
 g={k:rng.sample(allids,rng.randrange(0,7)) for k in ids};roots=rng.sample(allids,4);cases.append((g,roots))
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for g,roots in cases:
  x=call(a(g,roots),mode)
  h={k:v+v for k,v in reversed(list(g.items()))};h["unrelated"]=[]
  y=call(a(h,roots),mode)
  assert y["record_count"]==x["record_count"]+1;checks+=1
  assert y["unique_reference_edges"]==x["unique_reference_edges"];checks+=1
  assert x["roots"]==y["roots"];checks+=len(roots)*3
  positive+=2;out.extend([x,y])
 for q in ({},a({},[]),a({},["x","x"]),a({"x":[1]},["x"]),dict(records=[dict(id="x",references=[])]*2,roots=["x"]),a({str(i):[] for i in range(129)},["0"])):
  call(q,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
