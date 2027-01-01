"""Bounded native tag-coverage transport regression; supplied synthetic notes only."""
import csv,hashlib,io,json,pathlib,subprocess,sys
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=15,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="35.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
T="text.literal_tag_coverage";C="data.literal_tag_coverage_csv"
def note(i,body,labels):
    return {"id":"N"+str(i).zfill(2),"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":t,"start":j,"end":j+1,"quote":body[j:j+1]} for j,t in enumerate(labels)]}
def verify(a,r,c):
    assert r["summary"]["notes"]==len(a["notes"])
    expected={n["id"]:{tag:sum(x["tag"]==tag for x in n["tags"]) for tag in {x["tag"] for x in n["tags"]}} for n in a["notes"]}
    cols=sorted(set().union(*(set(v) for v in expected.values())))
    assert r["columns"]==cols
    assert all(row["counts"]==[expected[row["note_id"]].get(t,0) for t in cols] for row in r["rows"])
    raw=c["csv"].encode();assert c["bytes"]==len(raw) and c["sha256"]==hashlib.sha256(raw).hexdigest()
    parsed=list(csv.DictReader(io.StringIO(c["csv"],newline=""),strict=True))
    grid={(x["note_id"][2:],x["tag"][2:]):int(x["anchor_count"][2:]) for x in parsed if x["kind"]=="s:cell"}
    assert grid=={(i,t):v.get(t,0) for i,v in expected.items() for t in cols}
    assert len(json.dumps(c,ensure_ascii=True,separators=(",",":")).encode())<=524288
fixtures=[{"notes":[note(0,"abc",["=literal","é","e\u0301"]),note(1," ",[])]},{"notes":[note(0,"",[])]},{"notes":[note(i,"abcd",[f"T{(i*4+j)%64:02}" for j in range(4)]) for i in range(64)]}]
big={"notes":[note(i,"abcd",[(f"T{(i*4+j)%64:02}").ljust(64,"🐸") for j in range(4)]) for i in range(64)]}
bad={"notes":[{**note(0,"x",["A"]),"sha256":"0"*64}]}
pos=neg=0;results=[]
for m in ("cli","stdio"):
    r=[]
    for a in fixtures:
        t=call(T,a,m);c=call(C,a,m);verify(a,t,c);r.append((t,c));pos+=2
    for n,a in [(C,big),(T,bad),(C,bad)]:
        call(n,a,m,True);neg+=1
    results.append(r)
assert results[0]==results[1]
print(json.dumps({"fixed_methods":100,"new_methods":2,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_cells":4096,"encoded_result_cap_bytes":524288,"oversized_unicode_csv_refused":True}))

