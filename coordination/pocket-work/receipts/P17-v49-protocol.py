"""Fresh local v49 abstract rounding protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="data.abstract_rounded_label_coverage_csv"
lab=lambda s,m:dict(display=s,places=0,mode=m)
good=[dict(items=[dict(id="a",label=lab("0","half_even")),dict(id="b",label=lab("1","half_up")),dict(id="c")]),dict(items=[dict(id="a",label=lab("0","half_up")),dict(id="b",label=lab("1","half_up")),dict(id="c",label=None)])]
bad=[dict(items=[]),dict(items=[dict(id="a",label=["0"])])]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="49.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==114 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 for z,status,overall in [(x,"point","unknown"),(y,"empty","empty")]:
  raw=z["csv"].encode();assert z["bytes"]==len(raw) and z["sha256"]==hashlib.sha256(raw).hexdigest() and z["rows"]==19 and z["columns"]==15
  rr=list(csv.reader(io.StringIO(z["csv"],newline=""),strict=True));assert len(rr)==20
  summary={row[1]:row[-1] for row in [list(map(json.loads,r)) for r in rr[1:17]]}
  assert summary["observed_status"]==status and summary["complete_status"]==overall and not summary["complete"]
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=114,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
