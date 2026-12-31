"""Independent static geometry, exact table, status and refusal checks."""
import json,os,sys,subprocess,unittest,copy,random,hashlib,xml.etree.ElementTree as E
from html.parser import HTMLParser
from fractions import Fraction as F
from pathlib import Path
def load(n):
    if "AQ16_FIXTURES" in os.environ:return json.loads(os.environ["AQ16_FIXTURES"])[n]
    return json.loads(Path(__file__).with_name(n+".json").read_text())
def invoke(q,raw=False):
    cmd=[sys.executable,"-c",os.environ["AQ16_SOURCE"]] if "AQ16_SOURCE" in os.environ else [sys.executable,str(Path(__file__).with_name("dashboard.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),capture_output=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def req():
    return {"schema":"aq16-comparative-dashboard-v1","title":"Synthetic comparison",
            "decision":{"label":"Binary retrospective","status":"available","receipt":load("aq07-receipt")},
            "contrast":{"label":"Measurement contrast","status":"available","receipt":load("aq08-receipt")}}
def svg(s):return E.fromstring(s)
def attr(root,tag,kind):
    return [n for n in root.findall(".//{http://www.w3.org/2000/svg}"+tag) if n.attrib.get("data-kind")==kind]
class Tables(HTMLParser):
    def __init__(self):super().__init__();self.rows={};self.cur=None;self.collect=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="tr" and "data-key" in a:self.cur=a["data-key"];self.rows[self.cur]=[]
        if tag in ("td","th") and self.cur is not None:self.collect=True;self.rows[self.cur].append("")
    def handle_data(self,data):
        if self.collect:self.rows[self.cur][-1]+=data
    def handle_endtag(self,tag):
        if tag in ("td","th"):self.collect=False
        if tag=="tr":self.cur=None
class TestDashboard(unittest.TestCase):
    def test_exact_frontier_svg_and_all_table_rows(self):
        q=req();rc,o=invoke(q);self.assertEqual(rc,0);r=q["decision"]["receipt"]
        nodes=attr(svg(o["decision_svg"]),"circle","frontier")
        self.assertEqual([int(n.attrib["data-index"]) for n in nodes],r["frontier_policy_indices"])
        ymax=max(F(p["total_loss"]) for p in r["policies"]) or F(1)
        for n in nodes:
            p=r["policies"][int(n.attrib["data-index"])]
            self.assertLessEqual(abs(F(n.attrib["cx"])-(60+F(p["coverage"])*400)),F(1,1000))
            self.assertLessEqual(abs(F(n.attrib["cy"])-(230-F(p["total_loss"])*190/ymax)),F(1,1000))
        h=Tables();h.feed(o["html"]);self.assertEqual(len([k for k in h.rows if k.startswith("p")]),len(r["policies"]))
        for i,p in enumerate(r["policies"]):
            row=h.rows["p"+str(i)]
            self.assertEqual(row,[str(i),str(p["negative_cut"]),str(p["positive_cut"]),str(p["covered"]),p["coverage"],
                p["covered_error"] if p["covered_error"] is not None else "Undefined (no covered observations)",p["total_loss"],p["mean_loss"],
                "Frontier" if i in r["frontier_policy_indices"] else "Other"])
        self.assertIn("Undefined (no covered observations)",o["text"])
    def test_contrast_svg_geometry_and_exact_table(self):
        q=req();rc,o=invoke(q);self.assertEqual(rc,0);r=q["contrast"]["receipt"]
        root=svg(o["contrast_svg"]);bars=attr(root,"rect","squared")
        values=[F(r["margin_squared_exact"]),F(r["threshold_squared_exact"])]
        highest=max(values) or F(1)
        self.assertEqual(len(bars),2)
        for i,n in enumerate(bars):
            self.assertLessEqual(abs(F(n.attrib["width"])-300*values[i]/highest),F(1,1000))
        h=Tables();h.feed(o["html"])
        self.assertEqual(h.rows["contrast-margin"],["Margin squared",r["margin_squared_exact"],"m²"])
        self.assertEqual(h.rows["contrast-threshold"],["Threshold squared",r["threshold_squared_exact"],"m²"])
        self.assertIn("below",o["text"])
    def test_missing_refused_are_not_zero(self):
        q=req();q["decision"]={"label":"Unavailable outcomes","status":"missing","reason":"No synthetic receipt"};q["contrast"]={"label":"Refused","status":"refused","reason":"Producer refused input"}
        rc,o=invoke(q);self.assertEqual(rc,0);self.assertIsNone(o["decision_svg"]);self.assertIsNone(o["contrast_svg"])
        self.assertIn("Missing",o["html"]);self.assertIn("Refused",o["html"]);self.assertIn("No synthetic receipt",o["text"])
    def test_escape_and_static_semantics(self):
        q=req();q["title"]='<script>alert("x")</script>';q["decision"]["label"]='<img src=x onerror=evil>';q["contrast"]["label"]='A & B'
        rc,o=invoke(q);self.assertEqual(rc,0);self.assertNotIn("<script",o["html"]);self.assertNotIn("<img src=x",o["html"])
        self.assertIn("&lt;script&gt;",o["html"]);self.assertIn("&amp;",o["html"]);self.assertIn("lang=\"en\"",o["html"])
        self.assertIn("@media print",o["html"]);self.assertIn("scope=\"col\"",o["html"]);self.assertIn("<caption>",o["html"])
        self.assertIn("aria-labelledby",o["decision_svg"]);self.assertIn("aria-labelledby",o["contrast_svg"])
        self.assertNotIn("onclick=",o["html"])
    def test_decision_tamper(self):
        for mutate in [lambda r:r["policies"][0].update(covered=0),lambda r:r.update(frontier_policy_indices=[0]),
            lambda r:r["policies"][4].update(covered_error="0"),lambda r:r["policies"][0].update(total_loss="7"),
            lambda r:r["policies"][0].update(negative_cut=1),lambda r:r.update(cuts=["1",None])]:
            q=req();mutate(q["decision"]["receipt"]);self.assertEqual(invoke(q)[0],2)
    def test_contrast_tamper(self):
        for mutate in [lambda r:r.update(difference_exact="9/1"),lambda r:r.update(unit="cm"),
            lambda r:r.update(margin_vs_threshold="equal"),lambda r:r.update(variance_exact="1/1"),
            lambda r:r["pair_contributions"][0].update(variance_exact="0/1"),lambda r:r.update(zero_variance=True)]:
            q=req();mutate(q["contrast"]["receipt"]);self.assertEqual(invoke(q)[0],2)
    def test_boundaries(self):
        q=req();q["decision"]["receipt"]["policy_count"]=2146;self.assertEqual(invoke(q)[0],2)
        q=req();q["decision"]["receipt"]["count"]=10001;self.assertEqual(invoke(q)[0],2)
        q=req();q["contrast"]["label"]="x"*101;self.assertEqual(invoke(q)[0],2)
        q=req();q["contrast"]={"label":"x","status":"missing","receipt":{}};self.assertEqual(invoke(q)[0],2)
    def test_real_selective_boundary_and_zero_loss(self):
        src=os.environ.get("AQ16_SELECTIVE_SOURCE")
        if src is None:src=Path(__file__).with_name("selective_pinned.py").read_text()
        self.assertEqual(hashlib.sha256(src.encode()).hexdigest(),"61091c353adc42e0d2be213d1a35f7ad13340a7d5b2c7dfeaabbb099b7d85858")
        rows=[{"probability":i%64/64,"event":i%2} for i in range(10000)]
        p=subprocess.run([sys.executable,"-c",src],input=json.dumps({"schema":"aq07-selective-v1","observations":rows,"loss":{"false_positive":0,"false_negative":0,"abstain":0}}).encode(),capture_output=True,check=True,timeout=20)
        q=req();q["decision"]["receipt"]=json.loads(p.stdout)
        rc,o=invoke(q);self.assertEqual(rc,0,o.get("error"))
        self.assertEqual(q["decision"]["receipt"]["policy_count"],2145)
        h=Tables();h.feed(o["html"]);self.assertEqual(len([k for k in h.rows if k.startswith("p")]),2145)
        nodes=attr(svg(o["decision_svg"]),"circle","frontier");self.assertEqual(len(nodes),65)
        self.assertTrue(all(n.attrib["cy"]=="230.000" for n in nodes))
    def test_lexical_refusal_and_repeat(self):
        self.assertEqual(invoke('{"schema":"x","schema":"y"}',True)[0],2)
        self.assertEqual(invoke("x"*(2*1024*1024+1),True)[0],2)
        self.assertEqual(invoke(req()),invoke(req()))
if __name__=="__main__":unittest.main()
