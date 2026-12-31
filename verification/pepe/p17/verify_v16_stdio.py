"""Replay bounded v16 stdio protocol sessions from the exact clean source."""
import hashlib,json,pathlib,subprocess,sys
script=pathlib.Path(sys.argv[1]).resolve()/"native_data.py"
versions=("2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28")
def q(i,method,params=None):
    x={"jsonrpc":"2.0","id":i,"method":method}
    if params is not None:x["params"]=params
    return x
results=[]
for v in versions:
    a={"duration_frames":10,"cues":[{"id":"A","start":0,"end":6,"text":"Original silent metadata"},{"id":"B","start":6,"end":10,"text":""}]}
    b={"start_second":0,"end_second":1,"series":"Synthetic","intervals":[{"id":"A","series":"Synthetic","start":0,"end":1,"unit":"in","depth":"1"}]}
    qs=[q(1,"initialize",{"protocolVersion":v}),{"jsonrpc":"2.0","method":"notifications/initialized"},q(2,"tools/list"),q(3,"tools/call",{"name":"media.silent_cue_lanes","arguments":a}),q(4,"tools/call",{"name":"science.observed_interval_depth","arguments":{"start_second":1,"end_second":0,"series":"Synthetic","intervals":[]}}),q(5,"tools/call",{"name":"science.observed_interval_depth","arguments":b}),q(6,"ping")]
    p=subprocess.run([sys.executable,"-I","-B",str(script),"mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=15,check=True)
    r=list(map(json.loads,p.stdout.splitlines()));assert [x["id"] for x in r]==[1,2,3,4,5,6]
    negotiated=r[0]["result"]["protocolVersion"];assert negotiated==(v if v in versions[:4] else "2025-11-25")
    assert r[0]["result"]["serverInfo"]["version"]=="16.0.0"
    descriptors=r[1]["result"]["tools"];assert len(descriptors)==len({x["name"] for x in descriptors})==71
    x=json.loads(r[2]["result"]["content"][0]["text"]);assert x["lane_count"]==1 and len(x["assignments"])==2
    assert r[3]["error"]["code"]==-32602
    y=json.loads(r[4]["result"]["content"][0]["text"]);assert y["known_depth_mm"]=="127/5" and y["complete"] and r[5]["result"]=={}
    results.append({"requested":v,"negotiated":negotiated,"fixed_methods":71,"valid_calls":2,"refusal_recovery":True,"descriptor_sha256":hashlib.sha256(json.dumps(descriptors,sort_keys=True).encode()).hexdigest()})
assert len({r["descriptor_sha256"] for r in results})==1
print(json.dumps({"source_commit":"63c979ba2947a2a0d543e421f247fc14d03aea6b","stdio_sessions":5,"actual_calls":10,"refusals":5,"sessions":results,"scope":"Local historical stdio protocol replay only; no installed host or 2026-07-28 support claim."},indent=2))
