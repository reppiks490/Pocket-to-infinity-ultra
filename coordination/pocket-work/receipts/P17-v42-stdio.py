"""Fresh local v42 sparse abstract observations protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_layout_coverage"
good=[dict(matrix=[["1","0","0"],["0","1","0"]],items=[{"id":"a","x":"0","y":"0"},{"id":"b","x":"1/10","y":"0"},{"id":"c","x":"0"},{"id":"d","x":None,"y":" "}],places=0,mode="half_even"),dict(matrix=[["0","0","3"],["0","0","1"]],items=[{"id":"x"},{"id":"y","x":"0","y":None}],places=0,mode="half_up")]
bad=[dict(good[0],items=[{"id":"a","x":[]}]),dict(good[0],items=[{"id":"a"}]*2)]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="42.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==107 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["complete"]==2 and x["incomplete"]==2 and x["display_collisions"]==[{"display":["0","0"],"ids":["a","b"]}]
 assert y["complete"]==0 and y["incomplete"]==2 and y["inverse"] is None and all(r["transformed"] is None for r in y["records"])
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=107,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
