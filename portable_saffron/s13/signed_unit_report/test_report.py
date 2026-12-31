import json,subprocess,sys,unittest
from html.parser import HTMLParser
from pathlib import Path
root=Path(__file__).parent
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
class Fields(HTMLParser):
    def __init__(self):super().__init__();self.fields={};self.key=None;self.tags=[]
    def handle_starttag(self,t,a):
        self.tags.append(t);assert t not in ("script","iframe","object","form","link","base")
        assert not any(k.startswith("on") or k in ("src","href","action") for k,v in a)
        self.key=dict(a).get("data-field")
        if self.key:assert self.key not in self.fields;self.fields[self.key]=""
    def handle_data(self,s):
        if self.key:self.fields[self.key]+=s
    def handle_endtag(self,t):self.key=None
class Tests(unittest.TestCase):
    def check(self,raw):
        p=run("render_round.py",raw);q=run("unit_round.py",raw);self.assertEqual((p.returncode,q.returncode),(0,0),(p.stderr,q.stderr))
        d=json.loads(q.stdout);f=Fields();f.feed(p.stdout.decode())
        ex={k:str(v) for k,v in d.items() if k not in ("normalized_rows","rounding")}
        ex.update({"summary-"+k:str(v) for k,v in d["rounding"].items() if k!="rows"})
        for i,(a,b) in enumerate(zip(d["normalized_rows"],d["rounding"]["rows"])):
            ex.update({f"n-{i}-{k}":str(v) for k,v in a.items()})
            ex.update({f"r-{i}-{k}":str(v) for k,v in b.items() if k!="id"})
        self.assertEqual(f.fields,ex);self.assertEqual(f.tags.count("table"),1);self.assertEqual(p.stdout,run("render_round.py",raw).stdout)
    def test_example(self):self.check((root/"example.json").read_bytes())
    def test_max(self):
        p=[("999999999.99999999","m"),("-999999999999.99999","mm")]*255+[("0.005","m"),("-4","mm")]
        self.check(json.dumps({"dimension":"length","mode":"half_even","scale":6,"rows":[{"id":f"R{i}","value":v,"unit":u} for i,(v,u) in enumerate(p)]}).encode())
    def test_invalid(self):
        p=run("render_round.py",b"{}");self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
