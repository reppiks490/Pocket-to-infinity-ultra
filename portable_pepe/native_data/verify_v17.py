"""Fixed CLI/stdio parity for two reviewed literal document methods."""
import csv,hashlib,io,json,pathlib,subprocess,sys
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=15,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="81.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
T="text.literal_anchored_tag_index";B="doc.logical_booklet_sheet_plan"
def note(i,claims):
    body="🐸 abc";return {"id":i,"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":claims}
def anchor(t):return {"tag":t,"start":0,"end":1,"quote":"🐸"}
def check_tag(r,anchors,counts,pairs,untagged):
    assert r["anchor_count"]==anchors
    assert {x["tag"]:x["note_count"] for x in r["tags"]}==counts
    assert {(x["left"],x["right"]):x["note_ids"] for x in r["cooccurrences"]}==pairs
    assert r["untagged_note_ids"]==untagged
def check_booklet(r,n):
    assert r["pages"]==n and r["padded_pages"]%4==0 and r["blank_pages"]==r["padded_pages"]-n
    slots=[x[k] for x in r["sheets"] for k in ("front_right","back_left")]+[x[k] for x in reversed(r["sheets"]) for k in ("back_right","front_left")]
    assert slots==list(range(1,n+1))+[None]*r["blank_pages"]
    assert len(list(csv.DictReader(io.StringIO(r["csv"]))))==len(r["sheets"])
    assert r["html_sha256"]==hashlib.sha256(r["html"].encode()).hexdigest()
notes=[note("A",[anchor("é"),anchor("e\u0301")]),note("B",[anchor("é")]),note("C",[])]
cases=[(T,{"notes":notes},check_tag,(3,{"é":2,"e\u0301":1},{("e\u0301","é"):["A"]},["C"])),(T,{"notes":[note("A",[])]},check_tag,(0,{}, {},["A"])),(T,{"notes":[note("A",[anchor("One")])]},check_tag,(1,{"One":1},{},[]))]
cases += [(B,{"title":"Original & booklet","pages":n},check_booklet,(n,)) for n in (1,8,255)]
bad=[(T,{"notes":[{**notes[0],"sha256":"0"*64}]}),(T,{"notes":[note("A",[{**anchor("x"),"quote":"wrong"}])]}),(B,{"title":"Original","pages":257}),(B,{"title":"","pages":8})]
results=[];pos=neg=0
for mode in ("cli","stdio"):
    local=[]
    for n,a,f,args in cases:
        r=call(n,a,mode);f(r,*args);local.append(r);pos+=1
    for n,a in bad:call(n,a,mode,True);neg+=1
    results.append(local)
assert results[0]==results[1]
print(json.dumps({"fixed_methods":147,"new_methods":2,"positive_transport_calls":pos,"refusals":neg,"cli_stdio_exact_parity":True,"scope":"Literal tags and logical booklet placement only."}))

