"""Fresh local v32 typed CSV coverage protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="data.abstract_polynomial_coverage_csv"
good=[dict(points=[dict(x="0",y="0"),dict(x="1",y=None),dict(x="2",y="4"),{}],queries=["0","1","3"]),dict(points=[dict(x=str(i),y=str(i*i)) for i in range(12)],queries=["1/2"]*64)]
bad=[dict(points=[dict(x=[1]),{}],queries=["0"]),dict(points=[dict(x=9007199254740992),{}],queries=["0"])]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="32.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==97 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 for z in (x,y):assert hashlib.sha256(z["csv"].encode()).hexdigest()==z["sha256"] and len(z["csv"].encode())==z["bytes"]
 X,Y=[list(csv.DictReader(io.StringIO(z["csv"],newline=""))) for z in (x,y)]
 qx,qy=[[z for z in rows if z["kind"]=="query"] for rows in (X,Y)]
 assert X[0]["status"]=="unknown_incomplete" and qx[1]["scope"]=="known_subset" and qx[1]["y"]=="2" and qx[2]["y"]==""
 assert Y[0]["status"]=="complete" and len(qy)==64 and all(z["scope"]=="complete" and z["y"]=="1/4" for z in qy)
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=97,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
