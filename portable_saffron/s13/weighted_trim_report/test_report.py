import json,subprocess,sys,unittest
from html.parser import HTMLParser
from pathlib import Path
root=Path(__file__).parent
def run(b):return subprocess.run([sys.executable,"-B",str(root/"render_trim.py")],input=b,capture_output=True,timeout=5)
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.key=None;self.values={};self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag);self.key=dict(attrs).get("data-field")
        if self.key:self.values[self.key]=""
    def handle_data(self,data):
        if self.key:self.values[self.key]+=data
    def handle_endtag(self,tag):self.key=None
class Tests(unittest.TestCase):
    def verify(self,raw):
        p=run(raw);self.assertEqual(p.returncode,0,p.stderr)
        ref=subprocess.run([sys.executable,"-B",str(root/"weighted_trim.py")],input=raw,capture_output=True)
        self.assertEqual(ref.returncode,0);d=json.loads(ref.stdout)
        parser=Parser();parser.feed(p.stdout.decode())
        for k in ("mean","median","trimmed_mean","winsorized_mean","total_weight","retained_weight","trim_each_tail","input_sha256","zero_weight_rows"):
            self.assertEqual(parser.values.get(k),str(d[k]),k)
        for i,row in enumerate(d["bins"]):
            for k,v in row.items():self.assertEqual(parser.values.get(f"bin-{i}-{k}"),v)
        self.assertNotIn("script",parser.tags);self.assertEqual(parser.tags.count("h1"),1)
        self.assertIn("table",parser.tags);self.assertIn("caption",parser.tags)
    def test_example(self):self.verify((root/"example.json").read_bytes())
    def test_max_and_signed(self):
        self.verify(json.dumps({"trim_each_tail":"1/4","observations":[{"value":str(i-32),"weight":"1"} for i in range(64)]}).encode())
    def test_invalid(self):self.assertEqual((run(b"{}").returncode,run(b"{}").stdout),(2,b""))
if __name__=="__main__":unittest.main()
