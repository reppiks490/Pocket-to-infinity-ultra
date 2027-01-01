"""Fresh local v41 abstract decimal labels protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_layout_display"
good=[dict(matrix=[["1","0","1/3"],["0","1","0"]],points=[["0","1/2"],["1/1000","1/2"]],places=2,mode="half_even"),dict(matrix=[["1","0","0"],["0","1","0"]],points=[["-1/2","5/2"]],places=0,mode="half_up")]
bad=[dict(good[0],places=33),dict(good[0],mode="floor")]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="41.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==106 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["presentation"]["display_collisions"]==[{"display":["0.33","0.50"],"indices":[0,1]}] and x["transformed"]==[["1/3","1/2"],["1003/3000","1/2"]]
 assert y["presentation"]["rows"][0]["display"]==["-1","3"] and y["presentation"]["rows"][0]["display_minus_exact"]==["-1/2","1/2"]
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=106,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
