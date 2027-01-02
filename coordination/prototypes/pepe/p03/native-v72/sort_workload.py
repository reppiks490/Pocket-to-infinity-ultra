"""Independent native v70 typed stable row-sort workload."""
import json,sys,pathlib,subprocess,random,itertools,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.literal_typed_row_sort"
def call(a,mode,bad=False):
 if mode=="cli":
  r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert not r.returncode,r.stderr;return json.loads(r.stdout)
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="72.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
rng=random.Random(723)
def key(f,t,d,o):return dict(field=f,type=t,direction=d,state_order=o)
keys=[key("a","integer","asc",["value","null","missing"]),key("b","string","desc",["missing","value","null"])]
def ref(rows,ks):
 ids=list(range(len(rows)))
 for k in reversed(ks):
  f=k["field"];groups={s:[] for s in k["state_order"]}
  for i in ids:groups["missing" if f not in rows[i] else "null" if rows[i][f] is None else "value"].append(i)
  groups["value"].sort(key=lambda j:rows[j][f],reverse=k["direction"]=="desc")
  ids=[i for s in k["state_order"] for i in groups[s]]
 return ids
cases=[[],[{"a":None,"b":"雪"},{},{"a":0,"b":"a"}],[{"a":1,"b":"a","id":i} for i in range(12)]]
for n in (16,40,80):
 rows=[]
 for i in range(n):
  r={"id":i}
  if rng.randrange(5):r["a"]=rng.choice([None,-1,0,1,2])
  if rng.randrange(5):r["b"]=rng.choice([None,"","雪","á","a\u0301"])
  rows.append(r)
 cases.append(rows)
positive=negative=checks=0;receipts=[]
for mode in ("cli","stdio"):
 out=[]
 for rows in cases:
  order=ref(rows,keys);sortedrows=[rows[i] for i in order]
  reverse=[{**k,"direction":"desc" if k["direction"]=="asc" else "asc","state_order":list(reversed(k["state_order"]))} for k in keys]
  rename={"a":"数字","b":"文字"};renamed=[{rename.get(k,k):v for k,v in r.items()} for r in rows];renamedkeys=[{**k,"field":rename[k["field"]]} for k in keys]
  for r,k in [(rows,keys),(sortedrows,keys),(rows,reverse),(renamed,renamedkeys)]:
   z=call(dict(records=r,keys=k),mode);positive+=1;o=ref(r,k)
   assert z["order"]==o;assert z["records"]==[r[i] for i in o];assert [z["records"][i] for i in z["inverse"]]==r;assert z["row_count"]==len(r);checks+=4
   out.append(z)
 for a in ({},{"records":[{"a":False}],"keys":keys},{"records":[{}]*257,"keys":keys},{"records":[],"keys":[]},{"records":[],"keys":[keys[0],keys[0]]},{"records":[{"a":1.0}],"keys":keys}):
  call(a,mode,True);negative+=1
 receipts.append(out)
assert receipts[0]==receipts[1]
print(json.dumps(dict(positive=positive,expected_refusals=negative,independent_checks=checks,sha256=hashlib.sha256(json.dumps(receipts[0],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),local_only=True,installed_host=False),sort_keys=True))
