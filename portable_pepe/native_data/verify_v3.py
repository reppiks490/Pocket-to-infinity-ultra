"""Actual local CLI and MCP calls for six new fixed native methods."""
import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("native_data.py")
base=[sys.executable,"-I","-B",str(p)]
record={"id":"A","title":"Original notes","year":None}
milestone={"id":"A","baseline":"2000-02-28","revised":"2000-03-01"}
cases=[
 ("data.typed_transpose",{"row_count":2,"column_count":3,"rows":[[False,0,None],["é","e\u0301",-0.0]]},{"row_count":3,"column_count":2,"rows":[[False,"é"],[0,"e\u0301"],[None,-0.0]]}),
 ("project.milestone_variance",{"milestones":[milestone]},{"milestones":[{**milestone,"calendar_day_variance":2,"status":"later"}],"counts":{"later":1,"earlier":0,"unchanged":0,"unplanned":0,"unscheduled":0},"unit":"calendar days","comparable":1}),
 ("math.integer_apportion",{"units":5,"weights":[1,1,1]},{"allocations":[2,2,1],"total_units":5,"weight_sum":3,"method":"largest_remainder","tie_break":"input_order"}),
 ("research.citation_order",{"records":[record],"sections":[{"label":"one","citations":["A","A"]}]},{"sections":[{"label":"one","citations":[{"id":"A","number":1},{"id":"A","number":1}]}],"bibliography":[{**record,"number":1}],"uncited_ids":[],"authority":"caller supplied; not externally verified"}),
 ("science.degree_days",{"base_millicelsius":18000,"days":[{"date":"2024-01-01","min_millicelsius":16000,"max_millicelsius":18000}]},{"days":[{"date":"2024-01-01","heating_numerator":2000,"cooling_numerator":0}],"observed_days":1,"heating_numerator":2000,"cooling_numerator":0,"denominator":2000,"unit":"Celsius degree-days","method":"daily min/max midpoint; supplied dates only"}),
 ("doc.plain_pages",{"lines_per_page":2,"sections":[{"heading":"A","lines":["B","C"]}]},{"pages":[["A","B"],["C"]],"heading_locations":[{"heading":"A","page":1,"line":1}],"text":"A\nB\fC","scope":"prewrapped logical lines; not physical print measurement"})]
bad=[("data.typed_transpose",{"row_count":1,"column_count":2,"rows":[[1]]}),("project.milestone_variance",{"milestones":[{"id":"A","baseline":"2023-02-29","revised":None}]}),("math.integer_apportion",{"units":1,"weights":[0]}),("research.citation_order",{"records":[record],"sections":[{"label":"one","citations":["missing"]}]}),("science.degree_days",{"base_millicelsius":0,"days":[]}),("doc.plain_pages",{"lines_per_page":1,"sections":[{"heading":"A","lines":["B"]}]})]
req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Pocket-v3-test","version":"1"}}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
for i,(n,a,*_) in enumerate(cases+bad,3):req.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":a}})
r=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in req),text=True,encoding="utf-8",capture_output=True,timeout=10,check=True)
replies=list(map(json.loads,r.stdout.splitlines()));assert len(replies)==14 and len(replies[1]["result"]["tools"])==122
def cli(n,a):return subprocess.run(base+["call",n],input=json.dumps(a),text=True,encoding="utf-8",capture_output=True,timeout=5)
for i,(n,a,expected) in enumerate(cases,2):
    v=cli(n,a);assert v.returncode==0
    assert json.dumps(json.loads(v.stdout),sort_keys=True)==json.dumps(expected,sort_keys=True)
    assert json.dumps(json.loads(replies[i]["result"]["content"][0]["text"]),sort_keys=True)==json.dumps(expected,sort_keys=True)
for i,(n,a) in enumerate(bad,8):
    assert cli(n,a).returncode!=0 and replies[i]["error"]["code"]==-32602
print(json.dumps({"fixed_methods":122,"new_methods":6,"positive_transport_calls":12,"refusals":12}))
