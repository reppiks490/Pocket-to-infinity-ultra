"""Fresh local stdio v20 protocol acceptance; no installed host claim."""
import json,pathlib,subprocess,sys,hashlib
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
a={"before":[{"id":"A","value":"0"},{"id":"B","value":None}],"after":[{"id":"A","value":"1.5"},{"id":"C","value":"bad"}]}
S="study.paired_run_admission";C="data.paired_run_admission_csv"
result=[]
for v in versions:
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/list"},
        {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":S,"arguments":a}},
        {"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":C,"arguments":a}},
        {"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":S,"arguments":{"before":[{"id":"a"},{"id":"a"}],"after":[]}}},
        {"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":C,"arguments":{"before":[{"id":"=formula"}],"after":[]}}},
        {"jsonrpc":"2.0","id":7,"method":"ping"}]
    p=subprocess.run(BASE+["mcp"],text=True,input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,timeout=30,check=True)
    z=list(map(json.loads,p.stdout.splitlines())); assert [x["id"] for x in z]==list(range(1,8))
    init=z[0]["result"];chosen=v if v in versions[:4] else versions[3]
    assert init["protocolVersion"]==chosen and init["serverInfo"]["version"]=="20.0.0"
    assert len(z[1]["result"]["tools"])==82 and len({x["name"] for x in z[1]["result"]["tools"]})==82
    a0,b=[json.loads(z[i]["result"]["content"][0]["text"]) for i in (2,3)]
    assert a0["summary"]["eligible_fraction"]=="1/3" and a0["summary"]["union_ids"]==3
    assert b["sha256"]==hashlib.sha256(b["csv"].encode()).hexdigest() and "s:1/3" in b["csv"]
    assert z[4]["error"]["code"]==z[5]["error"]["code"]==-32602 and z[6]["result"]=={}
    result.append({"requested":v,"negotiated":chosen,"discovered":82,"ordinary_calls":2,"refusals":2})
print(json.dumps({"native_source":"a69a052c56a2da9a85c72471021450df5ee041dd","fresh_sessions":5,"rows":result,"scope":"Local stdio simulation only, no newer protocol or installed-host support claim."},indent=2))
