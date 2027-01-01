"""Fresh local v50 fixed-source protocol proof."""
import json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
n1="math.abstract_interval_sum";n2="math.abstract_piecewise_linear_level_set"
def row(a,b,c=True,d=True):return dict(lower=str(a),upper=str(b),lower_closed=c,upper_closed=d)
good=[(n1,dict(intervals=[row(0,1,False,True)]*64,target="0")),(n2,dict(points=[dict(x=str(i),y=str((-1)**i)) for i in range(64)],target="0"))]
bad=[(n1,dict(intervals=[row(1,1,False,True)],target="1")),(n2,dict(points=[dict(x="0",y="0")]*2,target="0"))]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,(name,a) in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="50.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==116 and n1 in names and n2 in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["attainable_total"]==row(0,64,False,True) and not x["compatible"]
 assert y["component_count"]==63 and y["components"][0]["lower"]=="1/2" and y["components"][-1]["lower"]=="125/2" and y["total_interval_width"]=="0"
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=116,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
