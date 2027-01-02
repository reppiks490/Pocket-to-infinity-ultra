"""Native v25 fixed typed fictional component CSV local verification."""
import json,csv,io,hashlib,pathlib,subprocess,sys
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
C="data.synthetic_weighted_component_csv";S="math.synthetic_weighted_component_coverage"
def call(n,a,m,bad=False):
 if m=="cli":
  r=subprocess.run(BASE+["call",n],input=json.dumps(a),capture_output=True,text=True,timeout=30)
  if bad:assert r.returncode and not r.stdout;return
  assert r.returncode==0,r.stderr;return json.loads(r.stdout)
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
 r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 init,z=map(json.loads,r.stdout.splitlines());assert init["result"]["serverInfo"]["version"]=="82.0.0"
 if bad:assert z["error"]["code"]==-32602;return
 return json.loads(z["result"]["content"][0]["text"])
H="kind id status weight maximum earned_type earned_json percent_exact display_percent meets_exact meets_display rounding_changes_threshold detail_value".split()
items=[dict(id=f"part{i:03}",maximum=20,weight=i+1) for i in range(500)];obs=[]
for i,x in enumerate(items):
 o={"id":x["id"]};v=[None,"",True,3.5,0,17,"=literal,雪🙂\r\n\"x\"",20][i%8]
 if i%11==0:continue
 if i%11!=1:o["earned"]=v
 obs.append(o)
a=dict(items=items,observations=obs,threshold_percent="33.333",places=3,mode="half_even")
b=dict(a,items=list(reversed(items)),observations=list(reversed(obs)))
c=dict(a,items=[],observations=[])
d=dict(a,items=[items[0]],observations=[{"id":"part000","earned":20}])
bad=[dict(a,items=items+[items[0]]),dict(a,observations=[{"id":"unknown","earned":1}]),dict(a,threshold_percent="101"),dict(a,observations=[{"id":"part000","earned":[1]}]),dict(a,items=items+[{"id":"extra","maximum":1,"weight":1}])]
pos=neg=0;both=[]
for m in ("cli","stdio"):
 result=[]
 for args in (a,b,c,d):
  x=call(C,args,m);s=call(S,args,m);pos+=1
  raw=x["csv"].encode();assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
  r=csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True);assert r.fieldnames==H;rows=list(r)
  assert len(rows)==20+len(args["items"])
  digest=hashlib.sha256(json.dumps(s,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
  assert rows[19]["detail_value"]=="sha256:"+digest
  for row,item in zip(rows[20:],s["items"]):
   assert row["id"]==item["id"] and row["status"]==item["status"]
   o=item.get("observation")
   if o is None or "earned" not in o:assert row["earned_json"]==""
   else:
    assert row["earned_json"].startswith("json:") and json.loads(row["earned_json"][5:])==o["earned"]
   assert row["percent_exact"]==((item["score"] or {}).get("percent_exact") or "")
  assert len(json.dumps(x,ensure_ascii=True,separators=(",",":")).encode())<=524288
  result.append(x)
 assert result[0]==result[1]
 for args in bad:call(C,args,m,True);neg+=1
 both.append(result)
assert both[0]==both[1]
print(json.dumps({"fixed_methods":148,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_data_rows":520,"result_cap_bytes":524288}))

