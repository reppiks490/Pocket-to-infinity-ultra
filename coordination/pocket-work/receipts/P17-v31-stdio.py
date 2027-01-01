"""Fresh local v31 sparse abstract coverage protocol proof."""
import json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_polynomial_coverage"
good=[dict(points=[dict(x="0",y="0"),dict(x="1",y=None),dict(x="2",y="4"),{}],queries=["0","1","3"]),dict(points=[dict(x=str(i),y=str(i*i)) for i in range(12)],queries=["1/2"]*64)]
bad=[dict(points=[dict(x=[1]),{}],queries=["0"]),dict(points=[dict(x=9007199254740992),{}],queries=["0"])]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="31.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==96 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["status"]=="unknown_incomplete" and x["full"] is None and x["known"]["queries"][1]["y"]=="2" and x["known"]["queries"][2]["y"] is None
 assert y["status"]=="complete" and y["known"]==y["full"] and all(z["y"]=="1/4" for z in y["full"]["queries"])
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=96,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
