"""Fresh local v30 abstract display protocol proof."""
import json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_polynomial_display"
def req(m,k=0,t="1/2"):return dict(data=dict(points=[dict(x="-1",y="-1"),dict(x="1",y="1")],queries=["-1/2","1/2","1/3","2"]),digits=k,mode=m,tolerance=t)
good=[req("half_even"),req("half_up")];bad=[req("half_up",19),req("half_even",0,"-1")]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="30.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==95 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert [z["display"] for z in x["queries"]]==["0","0","0",None] and [z["display"] for z in y["queries"]]==["-1","1","0",None]
 assert x["queries"][0]["residual"]=="1/2" and y["queries"][0]["residual"]=="-1/2"
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=95,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
