"""Native v25 fictional component CSV workload proof across two local transports."""
import pathlib,sys,json,subprocess,csv,io,hashlib,random
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
C="data.synthetic_weighted_component_csv";S="math.synthetic_weighted_component_coverage"
def call(n,a,m,bad=False):
 if m=="cli":
  r=subprocess.run(BASE+["call",n],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
 r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,z=map(json.loads,r.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="25.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
H="kind id status weight maximum earned_type earned_json percent_exact display_percent meets_exact meets_display rounding_changes_threshold detail_value".split()
def lit(v):return "json:"+json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def row(**kw):return {k:"" if kw.get(k) is None else str(kw[k]).lower() if type(kw[k]) is bool else str(kw[k]) for k in H}
cases=[]
for seed,t,places,mode in [(1,"0",0,"half_even"),(2,"33.333",2,"half_up"),(3,"89.995",2,"half_even"),(4,"100",6,"half_up")]:
 r=random.Random(seed);items=[];obs=[]
 for i in range(500):
  k=f"C{i:03}";m=r.choice([2,4,5,8,10,16,20,25,50,100]);items.append(dict(id=k,maximum=m,weight=r.randrange(1,10001)))
  if i%10==0:continue
  o={"id":k}
  if i%10!=1:o["earned"]=[None," ",True,3.5,0,r.randrange(m+1),"=literal,雪🙂\r\n\"x\"",m][(i+seed)%8]
  obs.append(o)
 cases.append(dict(items=items,observations=obs,threshold_percent=t,places=places,mode=mode))
results=[];pos=neg=fields=0
for m in ("cli","stdio"):
 got=[]
 for a in cases:
  x=call(C,a,m);s=call(S,a,m);pos+=1
  raw=x["csv"].encode();assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
  reader=csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True);assert reader.fieldnames==H
  actual=list(reader);assert len(actual)==520
  expect=[row(kind="policy",id=k,detail_value=lit(v)) for k,v in s["policy"].items()]
  expect.extend(row(kind="summary",id=k,detail_value=lit(v)) for k,v in s["summary"].items() if k!="observed_score")
  for k in ("percent_exact","threshold_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold","mode","places"):expect.append(row(kind="observed_score",id=k,detail_value=lit((s["summary"]["observed_score"] or {}).get(k))))
  expect.append(row(kind="digest",detail_value="sha256:"+hashlib.sha256(json.dumps(s,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()))
  for z in s["items"]:
   o=z.get("observation");v=o.get("earned") if o is not None else None;t="absent" if o is None else "missing" if "earned" not in o else "null" if v is None else {bool:"boolean",str:"text",int:"integer",float:"number"}[type(v)]
   expect.append(row(kind="item",id=z["id"],status=z["status"],weight=z["weight"],maximum=z["maximum"],earned_type=t,earned_json="" if t in ("absent","missing") else lit(v),**{k:(z["score"] or {}).get(k) for k in ("percent_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold")}))
  assert actual==expect;fields+=len(actual)*13
  call(C,dict(a,items=a["items"]+[a["items"][0]]),m,True);neg+=1
  call(C,dict(a,observations=[{"id":"unknown","earned":1}]),m,True);neg+=1
  got.append(x)
 results.append(got)
assert results[0]==results[1]
print(json.dumps({"workloads":4,"components_each":500,"csv_data_rows_each":520,"typed_fields":fields,"positive":pos,"refusals":neg,"exact_transport_parity":True}))
