"""Fixed native study and booklet coverage transport proof."""
import hashlib,json,pathlib,subprocess,sys,xml.etree.ElementTree as ET
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(base+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=30)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=30,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="41.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
rows=[{"id":"A","before":10,"after":8},{"id":"B","before":20,"after":18},{"id":"C","before":30,"after":28}]
sources=[{"id":"S","title":"Sample","pages":[{"page":1,"text":"3 of 4 completed.\nOnly once."}]}]
claims=[{"id":"C","source_id":"S","page":1,"claim":"75% completed","quote":"3 of 4","check_rate":True}]
plan={"start":"2026-12-28","holidays":["2026-12-29"],"tasks":[{"id":"A","title":"One","owner":"Demo","days":1,"depends":[]},{"id":"B","title":"Two","owner":"Demo","days":1,"depends":["A"]}]}
study={"title":"Sample <tag>","question":"Ordinary test","metric":"Time","unit":"s","rows":rows,"sources":sources,"claims":claims,"plan":plan}
page={"title":"Booklet","pages":5,"records":[{"page":1,"text":None,"sha256":None},{"page":5,"text":"🐸","sha256":hashlib.sha256("🐸".encode()).hexdigest()}]}
p="study.paired_measurements";e="study.literal_page_evidence";s="study.owner_workday_schedule";r="study.assess_report";b="doc.logical_booklet_coverage"
cases=[(p,{"rows":rows}),(e,{"sources":sources,"claims":claims}),(s,plan),(r,study),(b,page),(e,{"sources":sources,"claims":[{**claims[0],"quote":"not supplied"}]})]
bad=[(p,{"rows":[rows[0],rows[0]]}),(p,{"rows":[{**rows[0],"before":False},rows[1]]}),(e,{"sources":sources,"claims":[claims[0],claims[0]]}),(s,{**plan,"tasks":[{**plan["tasks"][0],"depends":["B"]},plan["tasks"][1]]}),(r,{**study,"unknown":1}),(b,{**page,"records":[{**page["records"][1],"sha256":"0"*64}]}),(b,{**page,"records":[{"page":True,"text":None,"sha256":None}]})]
outputs=[]
for m in ("cli","stdio"):
    o=[call(n,a,m) for n,a in cases]
    for n,a in bad:call(n,a,m,True)
    stats,ev,sched,report,book,missing=o
    assert stats["mean_delta"]==-2 and stats["ci95"]==[-2,-2] and stats["sign_p"]==0.25
    assert ev["evidence"][0]["status"]=="exact" and ev["evidence"][0]["rate_status"]=="consistent" and ev["evidence"][0]["start"]==0
    assert sched["schedule"]["finish"]=="2026-12-30" and sched["schedule"]["workdays"]==2
    assert ET.fromstring(sched["svg"]).tag.endswith("svg") and ET.fromstring(sched["drawio"]).tag=="mxfile"
    assert "Sample &lt;tag&gt;" in report["html"] and "Sample <tag>" not in report["html"] and report["study"]["stats"]==stats
    assert report["study"]["plan"]==sched["schedule"] and report["study"]["evidence"]==ev["evidence"]
    assert book["summary"]["supplied_fraction"]=="2/5" and book["summary"]["non_null_fraction"]=="1/5" and book["summary"]["padding"]==3
    assert missing["evidence"][0]["status"]=="not_found"
    outputs.append(o)
assert outputs[0]==outputs[1]
print(json.dumps({"fixed_methods":106,"new_methods":5,"positive_transport_calls":2*len(cases),"refusals":2*len(bad),"Exact_cli_stdio_parity":True,"sample_html_svg_drawio_verified":True}))
