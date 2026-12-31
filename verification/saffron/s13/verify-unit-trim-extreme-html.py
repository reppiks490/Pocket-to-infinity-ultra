"""Independent static HTML fields for exact high-denominator mixed-unit worksheets."""
import hashlib,json,pathlib,subprocess,sys
from html.parser import HTMLParser
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1])
pins={"render_unit.py":"0a54746cdd21d14a662e957f6bb0beb1a2ca712ed92b2b5bb8cefc5ebe88ba65","unit_trim.py":"c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe","weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=20)
class Fields(HTMLParser):
    def __init__(self):super().__init__();self.fields={};self.key=None;self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag);assert tag not in {"script","iframe","object","embed","form","link","base","audio","video"}
        assert not any(k.startswith("on") or k in {"src","href","action","srcdoc"} for k,v in attrs)
        d=dict(attrs);self.key=d.get("data-field")
        if self.key:assert self.key not in self.fields;self.fields[self.key]=""
    def handle_data(self,s):
        if self.key:self.fields[self.key]+=s
    def handle_endtag(self,tag):self.key=None
def parse(b):
    p=Fields();p.feed(b.decode());p.close()
    assert p.tags.count("table")==2 and p.tags.count("caption")==2 and p.tags.count("h1")==1 and p.tags.count("h2")==1
    return p.fields
vals=[F((-1)**i*(i+1),99999999977-2*i) for i in range(64)]
weights=[F(i+1,999999999937-2*i) for i in range(64)]
rows=[{"value":str(v*F(9,5) if i%3==1 else v),"unit":("C","F","K")[i%3],"weight":str(w)} for i,(v,w) in enumerate(zip(vals,weights))]
results=[]
for name,trim,pad in [("mixed_precision64","1/7",False),("near_half","499999999998/999999999999",False),("max_input","1/7",True)]:
    raw=json.dumps({"dimension":"temperature_difference","output_unit":"C","trim_each_tail":trim,"observations":rows},sort_keys=True).encode()
    if pad:raw+=b" "*(65536-len(raw))
    p=run("render_unit.py",raw);q=run("unit_trim.py",raw);assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    d=json.loads(q.stdout)
    expected={k:str(d[k]) for k in ("dimension","output_unit","input_sha256","normalized_input_sha256")}
    expected.update({k:str(d["worksheet"][k]) for k in ("mean","median","trimmed_mean","winsorized_mean","total_weight","retained_weight","trim_each_tail")})
    for i,r in enumerate(d["normalized_observations"]):
        for k,v in r.items():expected[f"obs-{i}-{k}"]=str(v)
    for i,r in enumerate(d["worksheet"]["bins"]):
        for k,v in r.items():expected[f"bin-{i}-{k}"]=str(v)
    fields=parse(p.stdout);assert fields==expected and len(fields)==459 and fields["input_sha256"]==sha(raw)
    assert F(fields["mean"])==sum(v*w for v,w in zip(vals,weights))/sum(weights)
    old=('data-field="mean">'+fields["mean"]+'</strong>').encode()
    assert p.stdout.count(old)==1
    changed=p.stdout.replace(old,b'data-field="mean">0</strong>')
    assert parse(changed)!=expected
    results.append({"case":name,"input_sha256":sha(raw),"input_bytes":len(raw),"html_sha256":sha(p.stdout),"html_bytes":len(p.stdout),"json_sha256":sha(q.stdout),"exact_fields":len(fields),"longest_field_chars":max(map(len,fields.values())),"changed_mean_detected":True})
p=run("render_unit.py",raw+b" ");assert p.returncode==2 and p.stdout==b""
print(json.dumps({"scope":"actual isolated static HTML fields, not browser layout, physical print or Pocket host","source_ref":"7f02ff3dd8cfbef4db47edc7cfe621bb2756e4f5","pins":pins,"python":sys.version.split()[0],"results":results,"oversize_refusal":p.stderr.decode().strip()},sort_keys=True,indent=2))
