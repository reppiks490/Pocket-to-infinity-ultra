"""Strict field extraction for high-denominator weighted static report."""
import hashlib,json,pathlib,subprocess,sys
from html.parser import HTMLParser
root=pathlib.Path(sys.argv[1])
pins={"weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558","render_trim.py":"7a9ca124c20c5c854f75944a3acf6e222185a387b46bc9ebb43441b1b78e1eda"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=10)
class Fields(HTMLParser):
    def __init__(self):super().__init__();self.key=None;self.fields={};self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag);d=dict(attrs)
        assert not any(k.startswith("on") or k in ("src","href") for k in d)
        if "data-field" in d:
            self.key=d["data-field"];assert self.key not in self.fields;self.fields[self.key]=""
    def handle_data(self,data):
        if self.key:self.fields[self.key]+=data
    def handle_endtag(self,tag):
        if self.key:self.key=None
rows=[{"value":f"{(-1)**i*(i+1)}/{999999999989-2*i}","weight":f"{i+1}/{999999999937-2*i}"} for i in range(64)]
cases=[]
for name,trim,pad in [("high_denominators","1/7",False),("near_half","499999999998/999999999999",False),("input_cap","1/7",True)]:
    raw=json.dumps({"trim_each_tail":trim,"observations":rows},sort_keys=True).encode()
    if pad:raw+=b" "*(65536-len(raw))
    p=run("render_trim.py",raw);q=run("weighted_trim.py",raw)
    assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    d=json.loads(q.stdout);parser=Fields();parser.feed(p.stdout.decode("utf8"))
    expected={k:str(d[k]) for k in ("mean","median","trimmed_mean","winsorized_mean","total_weight","retained_weight","trim_each_tail","input_sha256","zero_weight_rows")}
    for i,row in enumerate(d["bins"]):
        for k,v in row.items():expected[f"bin-{i}-{k}"]=v
    assert parser.fields==expected and len(expected)==201 and len(d["mean"])==1960
    assert not {"script","iframe","object","embed","form"}&set(parser.tags)
    assert d["input_sha256"]==sha(raw)
    cases.append({"case":name,"input_sha256":sha(raw),"input_bytes":len(raw),"html_sha256":sha(p.stdout),"html_bytes":len(p.stdout),"exact_field_count":len(expected),"longest_field":max(map(len,expected.values())),"browser_render":"NOT_RUN"})
p=run("render_trim.py",raw+b" ");assert p.returncode==2 and p.stdout==b""
print(json.dumps({"scope":"actual isolated fixed static HTML source and strict parser; no layout, print, browser save or deployment","source_ref":"e7bebc991940d47f1e1e00ecb10779d91d634579","pins":pins,"cases":cases,"refusal":p.stderr.decode().strip(),"python":sys.version.split()[0]},sort_keys=True,indent=2))
