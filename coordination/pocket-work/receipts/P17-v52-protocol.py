"""Fresh local v52 fixed-source protocol proof."""
import json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
n1=n2="math.abstract_category_partition"
def row(a,b,k):return dict(start=str(a),end=str(b),label=k)
def req(a,b,l=0,h=129):return dict(domain=[str(l),str(h)],left=a,right=b)
good=[(n1,req([row(4*i+1,4*i+2,"a") for i in range(32)],[row(4*i+3,4*i+4,"b") for i in range(32)])),(n2,req([],[]))]
bad=[(n1,req([row(0,2,"a"),row(1,3,"b")],[])),(n2,req([row(0,1,"")],[]))]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,(name,a) in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="52.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==118 and n1 in names and n2 in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert len(x["segments"])==129 and [z["length"] for z in x["categories"]]==["0","0","32","32","65"]
 assert y["match_fraction_given_joint"] is None and y["categories"][-1]["length"]=="129"
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=118,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
