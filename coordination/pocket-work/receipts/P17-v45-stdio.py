"""Fresh local v45 abstract rounding protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_difference_coverage"
good=[dict(items=[{"id":"a","value":"0"},{"id":"b","value":"1"},{"id":"c"},{"id":"d","value":"3"},{"id":"e","value":"3"}],order=2,places=0,mode="half_even"),dict(items=[{"id":"a","value":"0.49"},{"id":"b","value":"0.51"},{"id":"c","value":"0.49"}],order=2,places=0,mode="half_even")]
bad=[dict(good[0],items=[{"id":"a","value":"1"},{"id":"a","value":"2"}],order=1),dict(good[0],items=[{"id":"a","value":["1"]},{"id":"b","value":"2"}],order=1)]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="45.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==110 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert [z["known"] for z in x["levels"]]==[4,2,0] and [z["exact"] for z in x["levels"][1]["cells"]]==["1",None,None,"0"]
 assert y["levels"][2]["cells"][0]["early_minus_exact"]=="-49/25" and y["levels"][2]["cells"][0]["exact"]=="-1/25"
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=110,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
