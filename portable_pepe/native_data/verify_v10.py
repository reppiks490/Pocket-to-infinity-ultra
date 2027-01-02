"""Independent fixed local transport tests, synthetic supplied data only."""
import json,subprocess,sys,pathlib,hashlib
from html.parser import HTMLParser
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(name,args,mode,refuse=False):
    if mode=="cli":
        r=subprocess.run(BASE+["call",name],input=json.dumps(args),text=True,capture_output=True,timeout=10)
        if refuse:
            assert r.returncode!=0 and not r.stdout
            return
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":args}}]
    r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=10,check=True)
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="76.0.0"
    if refuse:
        assert z["error"]["code"]==-32602
        return
    return json.loads(z["result"]["content"][0]["text"])
def check(name,raw,mode):
    r=call(name,{"json_text":raw},mode)
    assert r["input_sha256"]==hashlib.sha256(raw.encode()).hexdigest()
    return r
contrast='{"colors":{"dark":"#000000","light":"#FFFFFF","muted":"#777777"},"pairs":[{"id":"A","foreground":"dark","background":"light","minimum":21},{"id":"B","foreground":"muted","background":"light","minimum":4.5}]}'
bounds='{"columns":[{"name":"x","lower":0,"upper":10}],"rows":[{"x":0.1},{"x":0.2},{},{"x":null},{"x":""}]}'
bounds_precise='{"columns":[{"name":"x","lower":0,"upper":9007199254740993}],"rows":[{"x":9007199254740993},{}]}'
invalid_type='{"columns":[{"name":"x","lower":0,"upper":10}],"rows":[{"x":false},{}]}'
coverage='{"start":"2024-02-27","end":"2024-03-04","spans":[{"id":"a","start":"2024-02-27","end":"2024-03-01"},{"id":"b","start":"2024-02-29","end":"2024-03-02"}]}'
empty='{"start":"1900-02-28","end":"1900-03-01","spans":[]}'
class Title(HTMLParser):
    def __init__(self):super().__init__();self.active=False;self.val=""
    def handle_starttag(self,t,a):
        if t=="h1":self.active=True
    def handle_endtag(self,t):
        if t=="h1":self.active=False
    def handle_data(self,s):
        if self.active:self.val+=s
pos=neg=0; prior=None
for mode in ("cli","stdio"):
    a=check("design.opaque_contrast_matrix",contrast,mode);pos+=1
    assert a["pairs"][0]["ratio"]==21 and a["pairs"][0]["meets_minimum"] and not a["pairs"][1]["meets_minimum"]
    b=check("data.missing_mean_bounds",bounds,mode);pos+=1
    assert b["columns"][0]["full_mean_bounds"]==["3/50","303/50"] and b["columns"][0]["observed_mean"]=="3/20"
    precision=check("data.missing_mean_bounds",bounds_precise,mode);pos+=1
    assert precision["columns"][0]["full_mean_bounds"]==["9007199254740993/2","9007199254740993"]
    invalid=check("data.missing_mean_bounds",invalid_type,mode);pos+=1
    assert invalid["columns"][0]["full_mean_bounds"] is None and invalid["columns"][0]["invalid_count"]==1
    c=check("project.civil_date_coverage",coverage,mode);pos+=1
    assert (c["covered_days"],c["overlap_days"],c["uncovered_days"])==(4,1,2)
    assert [x["days"] for x in c["segments"]]==[2,1,1,2]
    d=check("project.civil_date_coverage",empty,mode);pos+=1
    assert d["days"]==d["uncovered_days"]==1
    receipt={"pages":[["Heading","Body"]],"heading_locations":[{"heading":"Heading","page":1,"line":1}],"text":"Heading\nBody","scope":"prewrapped logical lines; not physical print measurement"}
    title="😀"*240
    h=call("doc.logical_pages_html",{"title":title,"receipt":receipt},mode);pos+=1
    t=Title();t.feed(h["html"]);assert t.val==title and h["html"].count("overflow-wrap:anywhere")==3
    result=[a,b,precision,invalid,c,d,h]
    if prior is not None:assert result==prior
    prior=result
    for name,args in [
      ("design.opaque_contrast_matrix",{"json_text":contrast.replace("#000000","#00000080")}),
      ("design.opaque_contrast_matrix",{"json_text":contrast.replace('"minimum":21','"minimum":true')}),
      ("data.missing_mean_bounds",{"json_text":bounds.replace('0.1','1e-1')}),
      ("data.missing_mean_bounds",{"json_text":bounds.replace('"x":0.1','"x":0.1,"x":0.2')}),
      ("project.civil_date_coverage",{"json_text":empty.replace('1900-02-28','1900-02-29')}),
      ("project.civil_date_coverage",{"json_text":coverage.replace('2024-03-01','2024-02-27')}),
      ("project.civil_date_coverage",{"json_text":"é"*32769}),
      ("project.civil_date_coverage",{"json_text":empty,"extra":True}),
      ("doc.logical_pages_html",{"title":title+"x","receipt":receipt})]:
        call(name,args,mode,True);neg+=1
print(json.dumps({"fixed_methods":142,"new_methods":3,"positive_transport_calls":pos,"refusals":neg,"scope":"local CLI and MCP stdio, not installed host or browser"}))
