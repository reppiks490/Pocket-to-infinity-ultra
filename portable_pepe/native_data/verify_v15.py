"""CLI and stdio parity for six reviewed, fixed literal productivity tools."""
import base64,csv,hashlib,io,json,pathlib,subprocess,sys,zipfile
from xml.etree import ElementTree as ET
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(name,args,mode,refused=False):
    if mode=="cli":
        r=subprocess.run(BASE+["call",name],input=json.dumps(args),text=True,capture_output=True,timeout=15)
        if refused:assert r.returncode!=0 and not r.stdout;return
        assert r.returncode==0,r.stderr;return json.loads(r.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":args}}]
    r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=15,check=True)
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="79.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
L="math.rational_linear_system";D="project.workday_milestone_variance";R="data.literal_record_reconcile";X="doc.literal_typed_xlsx";C="chart.paired_comparison_svg";I="text.literal_indent_preview"
def check_linear(r,status,solution=None):
    assert r["status"]==status and r["solution"]==solution
    if status=="unique":assert all(x==[0,1] for x in r["residual"])
def check_days(r,expected):
    assert [x["workdays"] for x in r["milestones"]]==expected
    assert [int(x["workdays"]) for x in csv.DictReader(io.StringIO(r["csv"]))]==expected
def check_record(r,counts,uncontested):
    assert r["counts"]==dict(zip(("agreed","left_only","right_only","conflict"),counts));assert r["uncontested"]==uncontested
    assert r["complete"]==(counts[-1]==0)
def check_xlsx(r,rows):
    raw=base64.b64decode(r["xlsx_base64"],validate=True);assert r["sha256"]==hashlib.sha256(raw).hexdigest()
    ns={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        val,typ=[ET.fromstring(z.read("xl/worksheets/sheet%d.xml"%i)) for i in (1,2)]
        assert not val.findall(".//m:f",ns)
        v={c.get("r"):c for c in val.findall(".//m:c",ns)}
        for j,x in enumerate(rows,1):
            ref=chr(64+j)+"1";t=typ.find(".//m:c[@r='"+ref+"']/m:is/m:t",ns)
            assert t.text==x["type"]
            if x["type"]=="null":assert ref not in v
            elif x["type"] in ("text","decimal"):assert (v[ref].find("m:is/m:t",ns).text or "")==x["value"]
            elif x["type"]=="integer":assert int(v[ref].find("m:v",ns).text)==x["value"]
            else:assert v[ref].find("m:v",ns).text==str(int(x["value"]))
def check_chart(r,axis,difference):
    assert r["axis"]==axis and [x["difference"] for x in r["rows"]]==difference
    assert hashlib.sha256(r["svg"].encode()).hexdigest()==r["sha256"];ET.fromstring(r["svg"])
def check_indent(r,original,expected):
    assert r["preview"]==expected;assert r["original"]==original
    s=r["preview"]
    for e in reversed(r["edits"]):s=s[:e["new_start"]]+e["original_prefix"]+s[e["new_end"]:]
    assert s==original
calendar={"start":"2026-12-21","end":"2026-12-31","weekdays":[1,2,3,4,5],"holidays":["2026-12-25"],"milestones":[{"id":"A","baseline":"2026-12-24","revised":"2026-12-28"},{"id":"B","baseline":"2026-12-28","revised":"2026-12-24"}]}
cells=[{"type":"null","value":None},{"type":"boolean","value":False},{"type":"integer","value":999999999999999},{"type":"decimal","value":"-0.000"},{"type":"text","value":"=3+5"},{"type":"text","value":"🐸\r\n<&"}]
chart={"title":"Before & after","before_label":"Old","after_label":"New","rows":[{"label":"A","before":-3,"after":7},{"label":"B","before":7,"after":-3}]}
cases=[
(L,{"matrix":[[[2,1],[1,1]],[[1,1],[1,1]]],"rhs":[[5,1],[3,1]]},check_linear,("unique",[[2,1],[1,1]])),
(L,{"matrix":[[[1,1],[1,1]],[[2,1],[2,1]]],"rhs":[[1,1],[2,1]]},check_linear,("non_unique",)),
(L,{"matrix":[[[1,1],[1,1]],[[2,1],[2,1]]],"rhs":[[1,1],[3,1]]},check_linear,("inconsistent",)),
(D,calendar,check_days,([1,-1],)),
(D,{**calendar,"weekdays":[7],"holidays":[]},check_days,([1,-1],)),
(R,{"left":{"n":None,"x":1,"a":True},"right":{"n":None,"x":True,"b":0}},check_record,((1,1,1,1),{"n":None,"a":True,"b":0})),
(R,{"left":{},"right":{"x":None}},check_record,((0,0,1,0),{"x":None})),
(X,{"rows":[cells]},check_xlsx,(cells,)),
(X,{"rows":[[{"type":"text","value":""}]]},check_xlsx,([{"type":"text","value":""}],)),
(C,chart,check_chart,([-3,7],[10,-10])),
(C,{**chart,"rows":[{"label":"A","before":0,"after":0}]},check_chart,([-1,1],[0])),
(I,{"text":"\t🐸\ttext\r\n \tend","tab_width":4},check_indent,("\t🐸\ttext\r\n \tend","    🐸\ttext\r\n    end")),
(I,{"text":"\u00a0\ttext","tab_width":8},check_indent,("\u00a0\ttext","\u00a0\ttext"))]
bad=[(L,{"matrix":[[[1,0]]],"rhs":[[1,1]]}),(L,{"matrix":[[[1,1]]],"rhs":[]}),
(D,{**calendar,"holidays":["2027-01-01"]}),(D,{**calendar,"weekdays":[1,1]}),
(R,{"left":{"x":1.0},"right":{}}),(R,{"left":{"x":[]},"right":{}}),
(X,{"rows":[[{"type":"formula","value":"3+5"}]]}),(X,{"rows":[[{"type":"text","value":"_x000D_"}]]}),
(C,{**chart,"after_label":"Old"}),(C,{**chart,"rows":[{"label":"A","before":True,"after":0}]}),
(I,{"text":"\t","tab_width":0}),(I,{"text":"\ud800","tab_width":4})]
positive=negative=0;all_results=[]
for mode in ("cli","stdio"):
    results=[]
    for name,a,check,args in cases:
        result=call(name,a,mode);check(result,*args);results.append(result);positive+=1
    for name,a in bad:call(name,a,mode,True);negative+=1
    all_results.append(results)
assert all_results[0]==all_results[1]
print(json.dumps({"fixed_methods":145,"new_methods":6,"positive_transport_calls":positive,"refusals":negative,"exact_cli_stdio_parity":True,"literal_artifact_checks":True}))

