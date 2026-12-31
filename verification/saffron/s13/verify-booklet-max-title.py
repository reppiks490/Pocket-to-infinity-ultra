"""Independent maximum-length literal title and logical page placement readback."""
import csv,hashlib,io,json,pathlib,sys
from html.parser import HTMLParser
root=pathlib.Path(sys.argv[1]);pin="1b2ca8adf1c54b85adebe89cc75708f44cdb259cf3ea0d37426afb5291474c3b"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"booklet_sheet_plan.py").read_bytes())==pin
sys.path.insert(0,str(root))
from booklet_sheet_plan import plan
class Parsed(HTMLParser):
    def __init__(self):super().__init__();self.active=None;self.values={k:[] for k in ("title","h1","caption","th","td")}
    def handle_starttag(self,t,attrs):
        assert t in {"html","meta","title","body","h1","p","table","caption","thead","tbody","tr","th","td"}
        assert not any(k.startswith("on") or k in ("src","href","action") for k,v in attrs)
        if t in self.values:self.active=t;self.values[t].append("")
    def handle_data(self,d):
        if self.active:self.values[self.active][-1]+=d
    def handle_endtag(self,t):
        if t==self.active:self.active=None
title=("Original <layout> & café e\u0301 🟦 \"page\" "*5)[:120];assert len(title)==120
records=[]
for n in (253,254,255,256):
    r=plan({"title":title,"pages":n});assert r["padded_pages"]==256 and r["blank_pages"]==256-n
    # Independent mapping: physical outer-to-inner position determined by logical pair index.
    expected=[]
    for sheet in range(64):
        low=2*sheet+1;high=257-low
        expected.append([sheet+1,high if high<=n else None,low,low+1,high-1 if high-1<=n else None])
    data=[list(x.values()) for x in r["sheets"]];assert data==expected
    actual=Parsed();actual.feed(r["html"]);v=actual.values
    assert v["title"]==v["h1"]==[title] and v["caption"]==["Logical booklet placement plan"]
    assert v["th"]==["Sheet","Front Left","Front Right","Back Left","Back Right"]
    assert v["td"]==[str(x) if x is not None else "Blank" for row in expected for x in row]
    assert list(csv.reader(io.StringIO(r["csv"])))[1:]==[[str(x) if x is not None else "" for x in row] for row in expected]
    assert sha(r["html"].encode())==r["html_sha256"]
    # Disconfirm swapping distinct page positions.
    altered=expected[0][:];altered[2],altered[3]=altered[3],altered[2];assert altered!=data[0]
    records.append({"pages":n,"sheets":64,"table_cells":len(v["td"]),"padded_blanks":256-n,"title_codepoints":len(title),"title_bytes":len(title.encode()),"html_sha256":r["html_sha256"],"csv_sha256":sha(r["csv"].encode()),"swapped_positions_detected":True})
try:plan({"title":title+"X","pages":256})
except ValueError:pass
else:raise AssertionError("121-codepoint title accepted")
print(json.dumps({"scope":"actual isolated logical placement/static literal text, not paper or browser rendering","source_ref":"f497dcd0468e0a737c81555e395420e7b0a71a83","source_sha256":pin,"results":records,"refusals":1,"python":sys.version.split()[0]},sort_keys=True,indent=2))
