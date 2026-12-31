import json,subprocess,sys,unittest
from pathlib import Path
from html.parser import HTMLParser
root=Path(__file__).parent
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=5)
class Fields(HTMLParser):
    def __init__(self):super().__init__();self.data={};self.key=None;self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag);d=dict(attrs);self.key=d.get("data-field")
        if self.key:self.data[self.key]=""
    def handle_data(self,s):
        if self.key:self.data[self.key]+=s
    def handle_endtag(self,tag):self.key=None
class Tests(unittest.TestCase):
    def check(self,raw):
        p=run("render_unit.py",raw);q=run("unit_trim.py",raw);self.assertEqual((p.returncode,q.returncode),(0,0))
        d=json.loads(q.stdout);parser=Fields();parser.feed(p.stdout.decode())
        expected={k:str(d[k]) for k in ("dimension","output_unit","input_sha256","normalized_input_sha256")}
        expected.update({k:str(d["worksheet"][k]) for k in ("mean","median","trimmed_mean","winsorized_mean","total_weight","retained_weight","trim_each_tail")})
        for i,r in enumerate(d["normalized_observations"]):
            for k,v in r.items():expected[f"obs-{i}-{k}"]=str(v)
        for i,r in enumerate(d["worksheet"]["bins"]):
            for k,v in r.items():expected[f"bin-{i}-{k}"]=str(v)
        self.assertEqual(parser.data,expected)
        self.assertFalse({"script","iframe","object","form"}&set(parser.tags))
        self.assertEqual(parser.tags.count("table"),2)
    def test_example(self):self.check((root/"example.json").read_bytes())
    def test_signed_max(self):self.check(json.dumps({"dimension":"temperature_difference","output_unit":"F","trim_each_tail":"1/4","observations":[{"value":str(i-32),"unit":"C","weight":"1/2"} for i in range(64)]}).encode())
    def test_invalid(self):
        p=run("render_unit.py",b"{}");self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
