import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("native_data.py")
base=[sys.executable,"-I","-B",str(p)]
a,b="a"*64,"b"*64
event=lambda n,d:{"entity_id":"x","sequence":n,"revision_id":str(n),"payload_sha256":d}
cases=[
 ("data.keyed_multiset_delta",{"before":[{"id":1,"v":0},{"id":1,"v":0},{"id":False,"v":"a"}],"after":[{"id":1,"v":0},{"id":1,"v":1},{"id":False,"v":"b"}],"key_fields":["id"]},lambda x:(x["unchanged_rows"],x["removed_rows"],x["added_rows"],x["duplicate_key_groups"],x["unique_changed_groups"])==(1,2,2,1,1) and [g["changes"] for g in x["groups"] if g["status"]=="duplicate_delta"]==[[]]),
 ("data.foreign_key_audit",{"parents":[{"k":False},{"k":0},{"k":False}],"children":[{"x":False},{"x":0},{"x":None},{}],"parent_keys":["k"],"child_keys":["x"]},lambda x:[r["status"] for r in x["children"]]==["ambiguous","valid","null","absent"] and x["children"][1]["parent_index"]==1 and x["duplicate_parent_groups"]==[{"group_id":0,"parent_indices":[0,2]}]),
 ("data.revision_sequence_audit",{"events":[event(1,a),event(2,b),event(3,a),event(5,a)],"windows":[{"entity_id":"x","start":1,"end":6}]},lambda x:x["entities"][0]["missing_ranges"]==[[4,4],[6,6]] and x["entities"][0]["reversions"]==[{"sequence":3,"prior_sequence":1,"payload_sha256":a}] and x["entities"][0]["repeated_digest_sequences"]==[]),
 ("data.revision_sequence_audit",{"events":[event(2,a)]},lambda x:x["window_mode"]=="observed_end" and x["entities"][0]["missing_ranges"]==[[1,1]])
]
bad=[
 ("data.keyed_multiset_delta",{"before":[{"id":None}],"after":[],"key_fields":["id"]}),
 ("data.foreign_key_audit",{"parents":[],"children":[],"parent_keys":["x"],"child_keys":["x","y"]}),
 ("data.revision_sequence_audit",{"events":[event(2,a)],"windows":[{"entity_id":"x","start":3,"end":4}]}),
 ("data.revision_sequence_audit",{"events":[],"windows":None})
]
req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
for i,(n,args,*_) in enumerate(cases+bad,3):req.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":args}})
r=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in req),text=True,capture_output=True,timeout=10,check=True)
replies=list(map(json.loads,r.stdout.splitlines()));assert len(replies)==2+len(cases)+len(bad)
assert replies[0]["result"]["serverInfo"]["version"]=="83.0.0" and len(replies[1]["result"]["tools"])==149
def cli(n,args):return subprocess.run(base+["call",n],input=json.dumps(args),text=True,capture_output=True,timeout=5)
for i,(n,args,check) in enumerate(cases,2):
 r=cli(n,args);assert r.returncode==0,r.stderr
 x=json.loads(r.stdout);assert check(x)
 assert json.dumps(x,sort_keys=True)==json.dumps(json.loads(replies[i]["result"]["content"][0]["text"]),sort_keys=True)
for i,(n,args) in enumerate(bad,2+len(cases)):
 assert cli(n,args).returncode!=0 and replies[i]["error"]["code"]==-32602
print(json.dumps({"fixed_methods":149,"new_methods":3,"positive_transport_calls":8,"refusals":8}))
