"""Fresh protocol exercise of v29 exact abstract interpolation."""
import json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_polynomial_interpolation"
def req(xs,ys,q):return dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],queries=list(map(str,q)))
o=10**20;good=[req([0,1,2],[0,1,4],["1/2","3"]),req([o,o+1,o+2],[0,1,4],[o+1,o+3])];bad=[req([0,0],[0,1],[0]),req([0,1],[0,1],["1/0"])]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="29.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==94 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["degree"]==y["degree"]==2 and x["queries"][0]["y"]=="1/4" and y["queries"][0]["y"]=="1" and y["float_x_collision"]
 assert all(z["queries"][1]["y"] is None and z["queries"][1]["status"]=="outside_declared_nodes" for z in (x,y))
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=94,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
