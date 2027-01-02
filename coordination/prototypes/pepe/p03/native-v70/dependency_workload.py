"""Independent native v70 typed dependency workload using row and field metamorphisms."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.observed_functional_dependency"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="70.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
def typed(r,k):return json.dumps([r[a] for a in k],ensure_ascii=True,separators=(",",":"))
def ref(rows,d,e):
 ids=[i for i,r in enumerate(rows) if all(k in r for k in d+e)]
 pairs=[(i,j) for i,j in itertools.combinations(ids,2) if typed(rows[i],d)==typed(rows[j],d)]
 bad=[(i,j) for i,j in pairs if typed(rows[i],e)!=typed(rows[j],e)]
 return len(ids),len(pairs),len(bad)
def args(rows,d=["a"],e=["b"]):return dict(records=rows,determinant=d,dependent=e)
rng=random.Random(703);pool=[False,0,True,1,None,"","雪","0","á","a\u0301"]
cases=[[],[{"a":None,"b":False},{"a":None,"b":0},{"a":None}], [{"a":0,"b":None}]*100]
cases.extend([{k:rng.choice(pool) for k in ("a","b") if rng.randrange(6)} for _ in range(n)] for n in (12,36,64))
variants=[]
for rows in cases:
 q=rows[:];rng.shuffle(q)
 renamed=[{("鍵" if k=="a" else "値"):v for k,v in r.items()} for r in rows]
 variants.append([args(rows),args(q),args(renamed,["鍵"],["値"]),args(rows+rows)])
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for variants4 in variants:
  base_results=None
  for ix,a in enumerate(variants4):
   z=call(a,mode);positive+=1;r=ref(a["records"],a["determinant"],a["dependent"]);assert (z["eligible"],z["comparable_pairs"],z["conflicting_pairs"])==r;checks+=3
   if ix==0:base_results=r
   if ix in (1,2):assert r==base_results;checks+=3
   if ix==3:assert r==(2*base_results[0],4*base_results[1]+base_results[0],4*base_results[2]);checks+=3
   out.append(z)
 for a in ({},args([{}]*257),args([{"a":1.0}]),args([{"a":[]}]),args([{"a":2**53}]),args([],["a","a"],["b"])):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
