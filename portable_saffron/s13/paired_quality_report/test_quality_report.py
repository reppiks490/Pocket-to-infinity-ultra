import hashlib,json,subprocess,sys,unittest
from pathlib import Path
from html.parser import HTMLParser
root=Path(__file__).parent
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
class Extract(HTMLParser):
    def __init__(self):super().__init__();self.fields={};self.key=None;self.tags=[]
    def handle_starttag(self,t,a):
        assert t not in ("script","iframe","object","form","link","base")
        assert not any(k.startswith("on") or k in ("src","href","action") for k,v in a)
        self.tags.append(t);self.key=dict(a).get("data-field")
        if self.key:assert self.key not in self.fields;self.fields[self.key]=""
    def handle_data(self,s):
        if self.key:self.fields[self.key]+=s
    def handle_endtag(self,t):self.key=None
class Tests(unittest.TestCase):
    def check(self,b):
        p=run("render_quality.py",b);q=run("pair_quality.py",b);self.assertEqual((p.returncode,q.returncode),(0,0))
        d=json.loads(q.stdout);ex={k:str(v) for k,v in d.items() if k not in ("fields","pair_receipts")}
        ex["pair_receipts_sha256"]=hashlib.sha256(json.dumps(d["pair_receipts"],ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        for i,f in enumerate(d["fields"]):
            for k,v in f.items():
                if isinstance(v,dict):
                    for x,y in v.items():ex[f"f-{i}-{k}-{x}"]=str(y)
                else:ex[f"f-{i}-{k}"]="No comparison" if v is None else str(v)
        x=Extract();x.feed(p.stdout.decode());self.assertEqual(x.fields,ex);self.assertEqual(x.tags.count("table"),1);self.assertEqual(p.stdout,run("render_quality.py",b).stdout)
    def test_example(self):self.check((root/"example.json").read_bytes())
    def test_escaped(self):self.check(json.dumps({"pairs":[{"id":"X","left":{"<tag> & é\r\n🟦":None},"right":{"<tag> & é\r\n🟦":""}}]}).encode())
    def test_max_empty(self):
        self.check(json.dumps({"pairs":[{"id":f"P{i}","left":{f"l{j}":None for j in range(128)},"right":{f"r{j}":0 for j in range(128)}} for i in range(64)]}).encode())
        self.check(b'{"pairs":[{"id":"X","left":{},"right":{}}]}')
    def test_invalid(self):p=run("render_quality.py",b"{}");self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
