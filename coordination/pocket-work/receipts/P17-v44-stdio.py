"""Fresh local v44 abstract rounding protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_difference_rounding"
good=[dict(values=["0.49","0.51","0.49"],order=2,places=0,mode="half_even"),dict(values=["-1/2","1/2","5/2"],order=2,places=0,mode="half_up")]
bad=[dict(good[0],places=33),dict(good[0],mode="floor")]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="44.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==109 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["levels"][1]["rounded_exact"]==["0","0"] and x["levels"][1]["rounded_inputs_first"]==["1","-1"] and x["levels"][2]["early_minus_exact"]==["-49/25"]
 assert y["levels"][0]["rounded_exact"]==["-1","1","3"] and y["levels"][0]["early_minus_exact"]==["-1/2","1/2","1/2"]
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=109,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
