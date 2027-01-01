"""Actual fixed local CLI and stdio calls with independent synthetic expectations."""
import json,pathlib,subprocess,sys,xml.etree.ElementTree as ET
p=pathlib.Path(__file__).with_name("native_data.py")
base=[sys.executable,"-I","-B",str(p)]
runs=[{"value":False,"count":2},{"value":0,"count":1},{"value":None,"count":1},{"value":"é","count":1},{"value":"e\u0301","count":1}]
values=[False,False,0,None,"é","e\u0301"]
cases=[
 ("data.scalar_runs_encode",{"values":values},{"length":6,"runs":runs}),
 ("data.scalar_runs_decode",{"length":6,"runs":runs},{"values":values}),
 ("math.rational_determinant",{"matrix":[[["1","2"],["2","3"]],[["3","4"],["4","5"]]]},{"numerator":"-1","denominator":"10","dimension":2,"singular":False}),
 ("calendar.iso_week_convert",{"date":"2005-01-01"},{"date":"2005-01-01","iso_year":2004,"iso_week":53,"iso_weekday":6,"week_start":"2004-12-27","week_end":"2005-01-02"}),
 ("calendar.iso_week_convert",{"iso_year":2004,"iso_week":53,"iso_weekday":6},{"date":"2005-01-01","iso_year":2004,"iso_week":53,"iso_weekday":6}),
 ("science.observed_rate_integral",{"max_gap_seconds":3,"samples":[{"second":0,"rate_ml_s":2},{"second":3,"rate_ml_s":4},{"second":8,"rate_ml_s":8}]},{"volume_numerator":18,"denominator":2,"covered_seconds":3,"excluded_seconds":5,"complete":False}),
 ("text.definition_variants",{"records":[{"term":"A","definition":"one","source_label":"X"},{"term":"A","definition":"two","source_label":"Y"}]},{"source_records":2,"terms_with_literal_variants":1,"terms":[{"term":"A","literal_variant_count":2,"review_needed":True,"variants":[{"definition":"one","source_labels":["X"]},{"definition":"two","source_labels":["Y"]}]}]}),
 ("data.literal_a1_range",{"rows":[[0,False,None],[3,4,5]],"start":"B1","end":"C2"},{"rows":[[False,None],[4,5]],"columns":["B","C"],"row_numbers":[1,2]}),
 ("chart.integer_histogram_svg",{"title":"Original & data","minimum":-4,"maximum":4,"bins":2,"values":[-5,-4,-1,0,4,5]},{"bins":[{"low":-4,"high":0,"count":2,"includes_high":False},{"low":0,"high":4,"count":2,"includes_high":True}],"below":1,"above":1,"total":6}),
 ("text.unicode_offsets",{"text":"a😀é","unit":"utf16_unit","offsets":[0,1,3,4]},{"boundaries":[{"codepoint":0,"utf8_byte":0,"utf16_unit":0},{"codepoint":1,"utf8_byte":1,"utf16_unit":1},{"codepoint":2,"utf8_byte":5,"utf16_unit":3},{"codepoint":3,"utf8_byte":7,"utf16_unit":4}]})
]
bad=[
 ("data.scalar_runs_encode",{"values":[{"x":1}]}),
 ("data.scalar_runs_decode",{"length":1,"runs":[{"value":0,"count":2}]}),
 ("math.rational_determinant",{"matrix":[[["1","0"]]]}),
 ("calendar.iso_week_convert",{"iso_year":2022,"iso_week":53,"iso_weekday":1}),
 ("science.observed_rate_integral",{"max_gap_seconds":3,"samples":[{"second":0,"rate_ml_s":2},{"second":0,"rate_ml_s":2}]}),
 ("text.definition_variants",{"records":[{"term":"x","definition":"a","source_label":"s"},{"term":"x","definition":"b","source_label":"s"}]}),
 ("data.literal_a1_range",{"rows":[[0]],"start":"A2","end":"A2"}),
 ("chart.integer_histogram_svg",{"title":"X","minimum":0,"maximum":7,"bins":3,"values":[]}),
 ("text.unicode_offsets",{"text":"😀","unit":"utf16_unit","offsets":[1]})
]
req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
for i,(name,args,*_) in enumerate(cases+bad,3):req.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
res=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in req),text=True,encoding="utf-8",capture_output=True,timeout=15,check=True)
replies=list(map(json.loads,res.stdout.splitlines()))
assert len(replies)==2+len(cases)+len(bad) and replies[0]["result"]["serverInfo"]["version"]=="41.0.0"
names=[x["name"] for x in replies[1]["result"]["tools"]];assert len(names)==len(set(names))==106
def cli(name,args):return subprocess.run(base+["call",name],input=json.dumps(args),text=True,encoding="utf-8",capture_output=True,timeout=5)
for i,(name,args,expected) in enumerate(cases,2):
 c=cli(name,args);assert c.returncode==0,c.stderr
 value=json.loads(c.stdout);mcp=json.loads(replies[i]["result"]["content"][0]["text"])
 assert json.dumps(value,sort_keys=True)==json.dumps(mcp,sort_keys=True)
 assert json.dumps({k:value[k] for k in expected},sort_keys=True)==json.dumps(expected,sort_keys=True),(name,value,expected)
 if name=="chart.integer_histogram_svg":
  svg=ET.fromstring(value["svg"]);ns={"s":"http://www.w3.org/2000/svg"}
  assert svg.find("s:title",ns).text==args["title"] and len([r for r in svg.findall("s:rect",ns) if "data-bin" in r.attrib])==2
for i,(name,args) in enumerate(bad,2+len(cases)):
 assert cli(name,args).returncode!=0 and replies[i]["error"]["code"]==-32602
print(json.dumps({"fixed_methods":106,"new_methods":9,"positive_transport_calls":2*len(cases),"refusals":2*len(bad)}))
