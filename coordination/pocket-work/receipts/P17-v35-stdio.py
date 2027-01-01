"""Fresh local v35 sparse category coverage protocol proof."""
import csv,io,hashlib,json,sys,pathlib,subprocess
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="data.abstract_category_count_coverage_csv"
good=[dict(categories=["a","b","c"],left={"a":"0","b":"2","c":None},right={"a":"1","b":"1"}),dict(categories=["a"],left={"a":"1"},right={"a":"2"})]
bad=[dict(categories=["a"],left={"b":"1"},right={"a":"1"}),dict(categories=["a"],left={"a":[1]},right={"a":"1"})]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="35.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==100 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 for result in (x,y):
  raw=result["csv"].encode();assert len(raw)==result["bytes"] and hashlib.sha256(raw).hexdigest()==result["sha256"]
 xr,yr=[list(csv.DictReader(io.StringIO(z["csv"],newline=""))) for z in (x,y)]
 xb=[z for z in xr if z["kind"]=="category"];yb=[z for z in yr if z["kind"]=="category"]
 assert xr[0]["scope"]=="unknown_incomplete" and xb[0]["scope"]=="known_subset" and xb[0]["left_count"]=="0" and xb[2]["left_raw"]=="json:null" and xb[2]["right_state"]=="absent" and xb[2]["right_share"]==""
 assert yr[0]["scope"]=="complete" and yb[0]["scope"]=="complete" and yb[0]["share_difference"]=="0" and any(z["metric"]=="raw_jaccard" and z["metric_value"]=="1/2" for z in yr)
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=100,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
