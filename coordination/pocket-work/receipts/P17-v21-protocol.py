"""Fresh local stdio protocol compatibility replay, fixed reviewed v21 methods."""
import subprocess,sys,json,pathlib,csv,io,hashlib
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
plan={"start":"2027-01-04","holidays":["2027-01-05"],"tasks":[{"id":"A","title":"Draft","owner":"Team","days":2,"depends":[]},{"id":"B","title":"Review","owner":"Team","days":1,"depends":["A"]}]}
a={"plan":plan,"observations":[{"id":"A","reported_days":0}]}
good=["study.roadmap_observation","data.roadmap_observation_csv"]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
results=[];pos=neg=0
for v in versions:
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,name in enumerate(good,3):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 for i,name in enumerate(good,5):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":{"plan":plan,"observations":[{"id":"X"}]}}})
 p=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 reply=list(map(json.loads,p.stdout.splitlines()));assert len(reply)==6
 init,ls,rr,cc,e1,e2=reply
 assert init["result"]["serverInfo"]["version"]=="21.0.0"
 assert init["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==84 and all(n in names for n in good)
 r=json.loads(rr["result"]["content"][0]["text"]);x=json.loads(cc["result"]["content"][0]["text"])
 assert r["summary"]["coverage_fraction"]=="1/2" and r["summary"]["variance_days"]==-2
 assert r["tasks"][0]["planned_finish"]=="2027-01-06"
 raw=x["csv"].encode();assert x["sha256"]==hashlib.sha256(raw).hexdigest() and x["bytes"]==len(raw)
 assert all(e["error"]["code"]==-32602 for e in [e1,e2])
 pos+=2;neg+=2;results.append((r,x))
 assert results[-1]==results[0]
print(json.dumps({"fresh_sessions":5,"descriptors":84,"positive":pos,"refusals":neg,"requests":versions,"future_request_fallback":"2025-11-25","local_only":True}))
