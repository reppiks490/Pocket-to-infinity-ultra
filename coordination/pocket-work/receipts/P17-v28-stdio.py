"""Fresh v28 local MCP protocol check for bounded inert ordinary craft CSV."""
import json,sys,pathlib,subprocess,hashlib,csv,io
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
name="data.ordinary_craft_pack_coverage_csv"
def req(p,z="1",v="0"):return dict(batches=1,items=[dict(id="paper",unit="sheet",per_batch=p,pack_size=z)],stock=[dict(id="paper",unit="sheet",available=v)])
good=[req("0.300000000000000000000000000001","0.1"),req("1",v=None)]
bad=[req("9007199254740992"),req("1","0")]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"];pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="28.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==93 and name in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 for o in (x,y):
  raw=o["csv"].encode();assert o["sha256"]==hashlib.sha256(raw).hexdigest() and o["bytes"]==len(raw)
 ar,br=[list(csv.DictReader(io.StringIO(o["csv"],newline="")))[-1] for o in (x,y)]
 assert ar["packs"]=="4" and ar["stock_json"]=='json:"0"'
 assert br["status"]=="null_quantity" and br["stock_json"]=="json:null" and br["packs"]==""
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=93,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
