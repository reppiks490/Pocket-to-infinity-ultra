"""Independent full logical-slot grid and literal title oracle."""
import csv,hashlib,io,json,sys
from collections import deque
from pathlib import Path
from fractions import Fraction
from booklet_coverage_csv import export_csv,verify_csv
PIN="2a831fc5c7751b6f038f1286a12499335b354948b0f57474b27d490cef1e813e"
assert hashlib.sha256(Path(__file__).with_name("booklet_coverage_csv.py").read_bytes()).hexdigest()==PIN
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(a):return json.dumps(a,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def run(n):
    title=('=, "café" cafe\u0301 🐸 ' * 20)[:120];assert len(title)==120
    records=[];page={}
    for i in range(1,n+1):
        kind=i%5
        if kind==0:state="not_supplied";h=length=bytes_=None
        elif kind==1:state="reported_null";h=length=bytes_=None;records.append({"page":i,"text":None,"sha256":None})
        else:
            body={2:"",3:" ",4:"A🐸e\u0301"}[kind];state={2:"empty",3:"whitespace",4:"text"}[kind];h=sha(body.encode());length=len(body);bytes_=len(body.encode());records.append({"page":i,"text":body,"sha256":h})
        page[i]=[f"i:{i}","s:"+state,"n:" if h is None else "s:"+h,"n:" if length is None else f"i:{length}","n:" if bytes_ is None else f"i:{bytes_}"]
    a={"title":title,"pages":n,"records":records}
    csv_text=export_csv({**a,"records":records[::-1]});g=list(csv.reader(io.StringIO(csv_text,newline=""),strict=True))
    padded=4*((n+3)//4)
    assert len(g)==14+n+padded and all(len(row)==10 for row in g)
    assert ["s:meta","s:title","s:"+title]+["n:"]*7 in g
    expected_pages=[["s:page","n:","n:",v[0],"n:","n:",*v[1:]] for v in page.values()]
    assert [x for x in g if x[0]=="s:page"]==expected_pages
    q=deque(range(1,padded+1));slots=[]
    for sheet in range(1,padded//4+1):
        for position,i in [("front_left",q.pop()),("front_right",q.popleft()),("back_left",q.popleft()),("back_right",q.pop())]:
            v=page.get(i,["n:","s:padding","n:","n:","n:"])
            slots.append(["s:slot","n:","n:",v[0],f"i:{sheet}","s:"+position,*v[1:]])
    assert not q and [x for x in g if x[0]=="s:slot"]==slots
    m={x[1]:x[2] for x in g if x[0]=="s:meta"}
    assert m["s:supplied_fraction"]=="s:"+str(Fraction(len(records),n))
    assert m["s:non_null_fraction"]=="s:"+str(Fraction(sum(r["text"] is not None for r in records),n))
    assert verify_csv(a,csv_text) and export_csv(a)==csv_text
    changed=csv_text.replace("s:front_left","s:front_right",1)
    try:verify_csv(a,changed)
    except ValueError:pass
    else:raise AssertionError("wrong slot accepted")
    return {"pages":n,"logical_slots":padded,"row_cells_exact":(n+padded)*10,"title_codepoints":len(title),"title_utf8_bytes":len(title.encode()),"input_sha256":sha(canon(a)),"csv_sha256":sha(csv_text.encode()),"csv_bytes":len(csv_text.encode()),"wrong_slot_refused":True}
if __name__=="__main__":print(json.dumps({"source_pr":600,"source_head":"8b6a266bb371be7305484579ae0577a8bce64968","source_sha256":PIN,"cases":[run(n) for n in (253,254,255,256)],"runtime":sys.version.split()[0],"scope":"Actual isolated logical page inventory grid, no physical print/installed host."},sort_keys=True,indent=2))
