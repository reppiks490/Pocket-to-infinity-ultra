"""Actual local CLI/stdio of new fixed operations and static markup regression."""
import json,subprocess,sys,pathlib,hashlib,csv,io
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
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="69.0.0"
    if refuse:
        assert z["error"]["code"]==-32602
        return
    return json.loads(z["result"]["content"][0]["text"])
class Parser(HTMLParser):
    def __init__(self):
        super().__init__();self.lines=[];self.active=False;self.viewport=False
    def handle_starttag(self,t,a):
        a=dict(a)
        if t=="meta" and a.get("name")=="viewport": self.viewport=True
        if "data-line" in a:self.lines.append("");self.active=True
    def handle_endtag(self,t):
        if t in ("p","h2"):self.active=False
    def handle_data(self,s):
        if self.active:self.lines[-1]+=s
raw={"columns":["a","é","e\u0301"],"rows":[{"a":False,"é":-0.0},{"a":None,"e\u0301":"😀"},{}]}
plan={"start":"2024-02-26","end":"2024-03-03","calendars":[{"id":"A","weekdays":[1,2,3,4,5],"open":["2024-03-02"],"closed":["2024-02-29"]},{"id":"B","weekdays":[2,3,4,5,6],"open":[],"closed":["2024-03-01"]}]}
def canon(x):return json.dumps(x,sort_keys=True)
pos=neg=0;reference=None
for mode in ("cli","stdio"):
    packed=call("data.sparse_records_pack",raw,mode);pos+=1
    assert packed["records"]==[{"present":"110","values":[False,-0.0]},{"present":"101","values":[None,"😀"]},{"present":"000","values":[]}]
    restored=call("data.sparse_records_restore",packed,mode);pos+=1
    assert canon(restored)==canon(raw)
    cal=call("calendar.shared_project_days",plan,mode);pos+=1
    assert cal["shared_dates"]==["2024-02-27","2024-02-28","2024-03-02"]
    assert [x[0] for x in list(csv.reader(io.StringIO(cal["csv"])))[1:] if x[1]=="yes"]==cal["shared_dates"]
    long="😀"*240
    receipt=call("doc.plain_pages",{"lines_per_page":3,"sections":[{"heading":"Heading","lines":[long]}]},mode);pos+=1
    html=call("doc.logical_pages_html",{"title":"Report","receipt":receipt},mode);pos+=1
    p=Parser();p.feed(html["html"]);assert p.viewport and p.lines==["Heading",long] and html["html"].count("overflow-wrap:anywhere")==3
    assert hashlib.sha256(html["html"].encode()).hexdigest()==html["html_sha256"]
    outputs=[packed,restored,cal,html]
    if reference is not None:assert canon(outputs)==canon(reference)
    reference=outputs
    for name,bad in [
        ("data.sparse_records_pack",dict(raw,columns=["a","a"])),
        ("data.sparse_records_pack",dict(raw,rows=[{"unexpected":0}])),
        ("data.sparse_records_restore",dict(packed,records=[{"present":"111","values":[False]}])),
        ("data.sparse_records_restore",dict(packed,records=[{"present":"１00","values":[1]}])),
        ("calendar.shared_project_days",dict(plan,end="2024-02-25")),
        ("calendar.shared_project_days",dict(plan,calendars=[plan["calendars"][0]]*2)),
        ("doc.logical_pages_html",{"title":"Report","receipt":dict(receipt,text="wrong")})]:
        call(name,bad,mode,True);neg+=1
print(json.dumps({"fixed_methods":135,"new_methods":3,"positive_transport_calls":pos,"refusals":neg,"static_reflow":True,"installed_host":False}))
