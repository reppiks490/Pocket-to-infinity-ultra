"""Fresh-process ordinary local task benchmark for pinned native v15."""
import base64,csv,hashlib,io,json,pathlib,statistics,subprocess,sys,time,zipfile
from xml.etree import ElementTree as ET
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve()/"native_data.py")]
def run(n,a,mode,refusal=False):
    start=time.perf_counter()
    if mode=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        elapsed=(time.perf_counter()-start)*1000
        if refusal:assert p.returncode!=0 and not p.stdout;return None,elapsed
        assert p.returncode==0,p.stderr;return json.loads(p.stdout),elapsed
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=15,check=True)
    elapsed=(time.perf_counter()-start)*1000
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="15.0.0"
    if refusal:assert z["error"]["code"]==-32602;return None,elapsed
    return json.loads(z["result"]["content"][0]["text"]),elapsed
L="math.rational_linear_system";D="project.workday_milestone_variance";R="data.literal_record_reconcile";X="doc.literal_typed_xlsx";C="chart.paired_comparison_svg";I="text.literal_indent_preview"
calendar={"start":"2027-01-01","end":"2027-01-10","weekdays":[1,2,3,4,5],"holidays":["2027-01-01"],"milestones":[{"id":"print","baseline":"2027-01-01","revised":"2027-01-08"}]}
rows=[[{"type":"integer","value":i},{"type":"decimal","value":f"{i}.0500"},{"type":"text","value":"=literal"},{"type":"boolean","value":bool(i%2)}] for i in range(32)]
chart={"title":"Classroom measurements","before_label":"Old","after_label":"New","rows":[{"label":"Sample "+str(i),"before":i,"after":2*i} for i in range(1,21)]}
cases=[(L,{"matrix":[[[1,2],[0,1],[0,1]],[[0,1],[2,3],[0,1]],[[0,1],[0,1],[3,4]]],"rhs":[[2,1],[2,1],[3,1]]}),
(D,calendar),(R,{"left":{"title":"Sample","count":3,"date":None},"right":{"title":"Sample","count":4,"flag":False}}),(X,{"rows":rows}),(C,chart),(I,{"text":"\talpha\n \tβ\tword\u2028\t🐸","tab_width":8})]
bad=[(L,{"matrix":[[[1,0]]],"rhs":[[1,1]]}),(D,{**calendar,"holidays":["2027-02-01"]}),(R,{"left":{"x":1.5},"right":{}}),(X,{"rows":[[{"type":"formula","value":"3+5"}]]}),(C,{**chart,"rows":[] }),(I,{"text":"\t","tab_width":0})]
def check(n,r):
    if n==L:assert r["solution"]==[[4,1],[3,1],[4,1]] and r["residual"]==[[0,1]]*3
    elif n==D:assert r["milestones"][0]["workdays"]==5 and list(csv.DictReader(io.StringIO(r["csv"])))[0]["workdays"]=="5"
    elif n==R:assert r["uncontested"]=={"title":"Sample","date":None,"flag":False} and r["counts"]["conflict"]==1
    elif n==X:
        raw=base64.b64decode(r["xlsx_base64"],validate=True);assert hashlib.sha256(raw).hexdigest()==r["sha256"]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            assert z.testzip() is None;ns={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            root=ET.fromstring(z.read("xl/worksheets/sheet1.xml"));assert len(root.findall(".//m:c",ns))==128 and not root.findall(".//m:f",ns)
            assert root.find(".//m:c[@r='B32']/m:is/m:t",ns).text=="31.0500"
    elif n==C:assert [x["difference"] for x in r["rows"]]==list(range(1,21)) and len(ET.fromstring(r["svg"]))>=4
    elif n==I:assert r["preview"]=="        alpha\n        β\tword\u2028        🐸"
results=[]
for n,a in cases:
    c,ct=run(n,a,"cli");s,st=run(n,a,"stdio");check(n,c);assert c==s
    results.append({"tool":n,"cli_ms":round(ct,2),"stdio_ms":round(st,2),"result_sha256":hashlib.sha256(json.dumps(c,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()})
for n,a in bad:
    for mode in ("cli","stdio"):run(n,a,mode,True)
print(json.dumps({"source_commit":"5d8ab1cc7aaea49baebf9ce1e333da49d57e6b02","positive_calls":12,"refusals":12,"results":results,"median_cli_ms":round(statistics.median(r["cli_ms"] for r in results),2),"median_stdio_ms":round(statistics.median(r["stdio_ms"] for r in results),2),"scope":"One fresh local process per actual call; no model, host or network benchmark."},indent=2))
