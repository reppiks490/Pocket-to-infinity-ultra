import copy,hashlib,json,re,subprocess,sys,unittest
from html.parser import HTMLParser
from xml.etree import ElementTree
from portable_lattice.l19.comparative.dashboard import render,MAX_INPUT_BYTES

def fixture():
    return {"title":"Synthetic <script> & charts","duration_unit":"tick","capacity_unit":"toy-unit",
            "grid":{"start":"2026-01-01T00:00:00Z","end":"2026-01-01T00:00:30Z","step_seconds":10,
                    "sources":[{"source_id":"<img onerror=x>","observations":["2026-01-01T00:00:00Z","2026-01-01T00:00:10Z"]},{"source_id":"B","observations":["2026-01-01T00:00:10Z"]}]},
            "capacity":{"window":[0,4],"capacity":2,"intervals":[{"id":"x","start":0,"end":2,"weight":3},{"id":"y","start":2,"end":3,"weight":2}]}}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[];self.attrs=[];self.text=[]
    def handle_starttag(self,tag,attrs):self.tags.append(tag);self.attrs.extend(attrs)
    def handle_data(self,data):self.text.append(data)
class Tests(unittest.TestCase):
    def test_recompute_and_separate_units(self):
        r=render(fixture());g=r["report"]["grid"];c=r["report"]["capacity"]
        self.assertEqual(g["counts"],dict(expected=3,union=2,common=1,uncovered=1))
        self.assertEqual(c["durations"]["over"],2);self.assertEqual(c["durations"]["at"],1);self.assertEqual(c["durations"]["under"],1)
        self.assertEqual(c["unit_time"]["overload"],"2")
        self.assertIn("UTC grid points",r["text"]);self.assertIn("toy-unit × tick",r["text"])
        self.assertIn("No source completeness",r["text"])
    def test_html_semantics_and_escaping(self):
        r=render(fixture());p=Parser();p.feed(r["html"])
        self.assertIn("main",p.tags);self.assertIn("caption",p.tags);self.assertIn("thead",p.tags)
        self.assertIn(("scope","col"),p.attrs);self.assertIn(("scope","row"),p.attrs)
        self.assertNotIn("script",p.tags);self.assertNotIn("img",p.tags);self.assertNotIn("input",p.tags)
        self.assertTrue(all(not k.startswith("on") and k not in ("href","src") for k,v in p.attrs))
        self.assertIn("<script>"," ".join(p.text));self.assertIn("<img onerror=x>"," ".join(p.text))
        for svg in re.findall(r"<svg\b.*?</svg>",r["html"],re.S):
            node=ElementTree.fromstring(svg);self.assertEqual(node.attrib["role"],"img")
            self.assertTrue(node.findall("{http://www.w3.org/2000/svg}title"));self.assertTrue(node.findall("{http://www.w3.org/2000/svg}text"))
        self.assertEqual(p.tags.count("svg"),2);self.assertEqual(p.tags.count("caption"),p.tags.count("table"))
        self.assertIn("Union",r["html"]);self.assertIn("2 / 3",r["html"])
    def test_hashes(self):
        r=render(fixture());h=r["hashes"]
        self.assertEqual(h["report_sha256"],sha(canon(r["report"])))
        self.assertEqual(h["html_sha256"],sha(r["html"].encode("utf-8")))
        self.assertEqual(h["text_sha256"],sha(r["text"].encode("utf-8")))
        self.assertEqual(len(h["source_sha256"]),64);self.assertEqual(len(r["report"]["component_sha256"]),4)
    def test_zero_explicit(self):
        x=fixture();x["grid"]["end"]=x["grid"]["start"];x["capacity"]["window"]=[0,0]
        r=render(x);self.assertIn("No expected grid points",r["html"]);self.assertIn("No duration",r["html"])
        self.assertIsNone(r["report"]["grid"]["union_fraction"])
    def test_invalid(self):
        for mutate in [lambda x:x["grid"].update(step_seconds=True),lambda x:x["capacity"].update(capacity=-1),lambda x:x.update(duration_unit=""),lambda x:x.update(title="\ud800"),lambda x:x.update(unsafe="x")]:
            x=fixture();mutate(x)
            with self.assertRaises(ValueError):render(x)
    def test_deterministic_and_no_mutation(self):
        x=fixture();y=copy.deepcopy(x);r=render(x);self.assertEqual(x,y);self.assertEqual(r,render(x))
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l19.comparative.dashboard"]
        raw=canon(fixture());a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),render(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

