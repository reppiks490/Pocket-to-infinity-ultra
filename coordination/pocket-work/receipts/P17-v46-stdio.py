"""Fresh local v46 abstract rounding protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_rounded_label_preimage"
good=[dict(display="-1.2",places=1,mode="half_up"),dict(display="0.00",places=2,mode="half_even")]
bad=[dict(display="-0.00",places=2,mode="half_even"),dict(display="1",places=True,mode="half_up")]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="46.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==111 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["lower"]=="-5/4" and x["upper"]=="-23/20" and not x["lower_closed"] and x["upper_closed"]
 assert y["lower"]=="-1/200" and y["upper"]=="1/200" and y["lower_closed"] and y["upper_closed"]
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=111,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
