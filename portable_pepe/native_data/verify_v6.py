import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("native_data.py");base=[sys.executable,"-I","-B",str(p)]
row={"measurement_id":"x","unit":"m","window_start":"2026-01-01T00:00:00Z","window_end":"2026-01-01T00:01:00Z","revision_id":"r"}
claims=[dict(row,source_id="a",value="-1.25"),dict(row,source_id="b",value="2.25"),dict(row,source_id="c",unit="cm",value="350")]
walk={"source_vocab":[False,0,0.0],"target_vocab":["b","i","r"],"selected_version":"v2","cardinality":"one_to_one","edges":[{"source":s,"target":t,"version":"v2"} for s,t in [(False,"b"),(0,"i"),(-0.0,"r")]]}
def measurement(x,disagree):
 g=next(y for y in x["groups"] if y["unit"]=="m");h=next(y for y in x["groups"] if y["unit"]=="cm")
 return g["cross_source_spread"]=="3.5" and g["tolerance_disagreement"] is disagree and not h["comparable"]
cases=[
 ("science.measurement_claim_reconcile",{"claims":claims,"tolerance":"3.5"},lambda x:measurement(x,False)),
 ("science.measurement_claim_reconcile",{"claims":claims,"tolerance":"3.4999"},lambda x:measurement(x,True)),
 ("data.category_crosswalk_audit",walk,lambda x:x["valid"] and x["selected"]["counts"]["mapped_sources"]==3),
 ("data.category_crosswalk_audit",{**walk,"edges":walk["edges"]+[{"source":False,"target":"r","version":"v2"}]},lambda x:not x["valid"] and x["selected"]["conflicting_sources"]==[{"source":False,"targets":["b","r"]}])
]
bad=[
 ("science.measurement_claim_reconcile",{"claims":claims,"tolerance":"-1"}),
 ("science.measurement_claim_reconcile",{"claims":[dict(claims[0],value="1e2")],"tolerance":"0"}),
 ("data.category_crosswalk_audit",{**walk,"source_vocab":[0.0,-0.0]}),
 ("data.category_crosswalk_audit",{**walk,"source_vocab":[9007199254740992]}),
 ("data.category_crosswalk_audit",{**walk,"cardinality":"guess"})
]
req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
for i,(n,a,*_) in enumerate(cases+bad,3):req.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":a}})
r=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in req),text=True,capture_output=True,timeout=15,check=True)
responses=list(map(json.loads,r.stdout.splitlines()));assert len(responses)==2+len(cases)+len(bad) and responses[0]["result"]["serverInfo"]["version"]=="65.0.0" and len(responses[1]["result"]["tools"])==131
def cli(n,a):return subprocess.run(base+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=5)
for i,(n,a,check) in enumerate(cases,2):
 r=cli(n,a);assert r.returncode==0,r.stderr
 v=json.loads(r.stdout);assert check(v)
 assert json.dumps(v,sort_keys=True)==json.dumps(json.loads(responses[i]["result"]["content"][0]["text"]),sort_keys=True)
for i,(n,a) in enumerate(bad,2+len(cases)):
 assert cli(n,a).returncode!=0 and responses[i]["error"]["code"]==-32602
print(json.dumps({"fixed_methods":131,"new_methods":2,"positive_transport_calls":8,"refusals":10}))
