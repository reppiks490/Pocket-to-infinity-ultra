import json,pathlib,subprocess,sys,unittest
from html.parser import HTMLParser
HERE=pathlib.Path(__file__).resolve().parent
def cli(obj=None,raw=None,form="json"):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"manual.py"),"--format",form],
        input=raw if raw is not None else json.dumps(obj).encode(),capture_output=True,timeout=10)
def fixture():return json.loads((HERE/"example.json").read_text())
class Collector(HTMLParser):
    def __init__(self):super().__init__();self.ids=[];self.hrefs=[];self.head=[];self.tags=[]
    def handle_starttag(self,t,attrs):
        self.tags.append(t);a=dict(attrs)
        if "id" in a:self.ids.append(a["id"])
        if "href" in a:self.hrefs.append(a["href"])
        if t in ("h1","h2","h3","h4","h5"):self.head.append(t)
class TestManual(unittest.TestCase):
    def test_outline_reference_oracle(self):
        p=cli(fixture());self.assertEqual(p.returncode,0);o=json.loads(p.stdout)
        self.assertEqual([(i["id"],i["parent"]) for i in o["outline"]],[("overview",None),("steps","overview"),("checks",None)])
        self.assertEqual(o["counts"],{"sections":3,"resolved":2,"broken":1})
        self.assertEqual([(a["source"],a["target"],a["status"]) for a in o["reference_audit"]],
              [("overview","steps","resolved"),("checks","diagram","broken"),("checks","overview","resolved")])
        c=Collector();c.feed(o["html"]);self.assertEqual(c.head,["h1","h2","h3","h2"])
        self.assertEqual(c.ids,["s-overview","s-steps","s-checks"])
        self.assertTrue(all(h.startswith("#") and h[1:] in c.ids for h in c.hrefs))
        self.assertEqual(o["toc"][0]["children"][0]["id"],"steps")
        self.assertIn("missing target: diagram",o["text"])
    def test_literal_escape_and_modes(self):
        q=fixture();q["title"]="<script>alert(1)</script> & guide"
        q["sections"][0]["blocks"][0]["text"]="<img src=x onerror=x> & content"
        o=json.loads(cli(q).stdout);c=Collector();c.feed(o["html"])
        self.assertNotIn("script",c.tags);self.assertNotIn("img",c.tags)
        self.assertIn("&lt;script&gt;",o["html"]);self.assertIn("<img src=x onerror=x>",o["text"])
        self.assertEqual(cli(q,form="html").stdout,o["html"].encode())
        self.assertEqual(cli(q,form="text").stdout,o["text"].encode())
        self.assertEqual(cli(q).stdout,cli(q).stdout)
    def test_hierarchy_and_bounds(self):
        s=[{"id":f"s{i}","title":f"Section {i}","level":1,"blocks":[]} for i in range(120)]
        q={"title":"Manual","sections":s}
        self.assertEqual(json.loads(cli(q).stdout)["counts"]["sections"],120)
        s.append({"id":"extra","title":"Extra","level":1,"blocks":[]})
        self.assertEqual(cli(q).returncode,2)
        q=fixture();q["sections"][0]["level"]=2;self.assertEqual(cli(q).returncode,2)
        q=fixture();q["sections"][1]["level"]=3;self.assertEqual(cli(q).returncode,2)
    def test_invalid_format_and_links(self):
        for b in ({"type":"html","text":"<script/>"},{"type":"reference","label":"X","target":"https://example.com"},
                  {"type":"reference","label":"X","target":"#overview"},{"type":"reference","label":"X","target":"javascript:alert(1)"},
                  {"type":"paragraph","text":"line\nbreak"},{"type":"paragraph","text":"X","style":"font-size:2rem"}):
            q=fixture();q["sections"][0]["blocks"]=[b]
            p=cli(q,form="html");self.assertEqual((p.returncode,p.stdout),(2,b""))
        q=fixture();q["sections"][1]["id"]="overview";self.assertEqual(cli(q).returncode,2)
        q=fixture();q["sections"][1]["level"]=True;self.assertEqual(cli(q).returncode,2)
    def test_parser_limits(self):
        for raw in (b'\xff',b'NaN',b'{"title":"a","title":"b","sections":[]}',b' '*262145):
            self.assertEqual(cli(raw=raw).returncode,2)
if __name__=="__main__":unittest.main()
