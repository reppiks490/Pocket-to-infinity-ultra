"""Independent native v78 partition invariants."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.literal_typed_sparse_pivot"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="78.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(1610);pool=[None,False,0,True,1,"1","雪","é","e\u0301",""]
def args(rows,flip=False):return dict(records=rows,row_field="c" if flip else "r",column_field="r" if flip else "c",value_field="v")
cases=[[{k:rng.choice(pool) for k in ("r","c","v") if rng.randrange(4)} for j in range(24+i)] for i in range(12)]
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for rows in cases:
  a=call(args(rows),mode);b=call(args(rows,True),mode)
  assert a["row_axis"]==b["column_axis"] and a["column_axis"]==b["row_axis"];checks+=2
  assert a["collision_cell_count"]==b["collision_cell_count"] and a["unobserved_cell_count"]==b["unobserved_cell_count"];checks+=2
  want=sorted([dict(c,row=c["column"],column=c["row"]) for c in a["cells"]],key=lambda c:(c["row"],c["column"]))
  assert b["cells"]==want;checks+=1
  for z in (a,b):
   assert sorted(o["source_index"] for c in z["cells"] for o in c["observations"])==list(range(len(rows)));checks+=1
  positive+=2;out.extend([a,b])
 for a in ({},args([{}]*257),args([{"r":1.0}]),dict(args([]),row_field=""),dict(args([]),value_field="c"),args([{"r":2**53}])):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,receipt_sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
