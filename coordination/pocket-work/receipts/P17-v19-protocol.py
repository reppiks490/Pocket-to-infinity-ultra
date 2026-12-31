"""Fresh local MCP protocol smoke for exact native v19; not installed-host activation."""
import json,pathlib,subprocess,sys,hashlib
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
pairs={"rows":[{"id":"a","before":8,"after":4},{"id":"b","before":12,"after":8}]}
book={"title":"Five pages","pages":5,"records":[{"page":5,"text":"A","sha256":hashlib.sha256(b"A").hexdigest()}]}
result=[]
for v in versions:
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/list"},
        {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"study.paired_measurements","arguments":pairs}},
        {"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"doc.logical_booklet_coverage","arguments":book}},
        {"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"study.paired_measurements","arguments":{"rows":[]}}},
        {"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"doc.logical_booklet_coverage","arguments":{"title":"invalid","pages":0,"records":[]}}},
        {"jsonrpc":"2.0","id":7,"method":"ping"}]
    p=subprocess.run(BASE+["mcp"],text=True,input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,timeout=30,check=True)
    z=list(map(json.loads,p.stdout.splitlines())); assert [x["id"] for x in z]==list(range(1,8))
    init=z[0]["result"];chosen=v if v in versions[:4] else versions[3]
    assert init["protocolVersion"]==chosen and init["serverInfo"]["version"]=="19.0.0"
    assert len(z[1]["result"]["tools"])==80 and len({x["name"] for x in z[1]["result"]["tools"]})==80
    a,b=[json.loads(z[i]["result"]["content"][0]["text"]) for i in (2,3)]
    assert a["mean_delta"]==-4 and a["ci95"]==[-4,-4]
    assert b["summary"]["supplied_fraction"]=="1/5" and b["summary"]["padding"]==3
    assert z[4]["error"]["code"]==z[5]["error"]["code"]==-32602 and z[6]["result"]=={}
    result.append({"requested":v,"negotiated":chosen,"discovered":80,"ordinary_calls":2,"refusals":2})
print(json.dumps({"native_source":"e4f65bcca2fcf5bfb1add9b46f44df20507cdfdc","fresh_sessions":5,"rows":result,"scope":"Local stdio simulation on verified source only, no newer protocol claim or installed-host activation."},indent=2))
