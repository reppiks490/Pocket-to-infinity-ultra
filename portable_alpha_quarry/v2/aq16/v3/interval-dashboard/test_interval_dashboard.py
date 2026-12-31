"""Fixed two-receipt static dashboard CLI tests."""
import hashlib,json,os,sys,subprocess,unittest,copy,xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path
from html.parser import HTMLParser
def get_sources():
    if "AQ16B_SOURCES" in os.environ:return json.loads(os.environ["AQ16B_SOURCES"])
    return {n:Path(__file__).with_name(n+".py").read_text() for n in ("dashboard_pinned","heldout_pinned","interval_dashboard")}
SRC=get_sources()
assert hashlib.sha256(SRC["dashboard_pinned"].encode()).hexdigest()=="dea1b319d06bac713011bc4c4d6e5415859695ad244d8f4a47579604995dc5a4"
assert hashlib.sha256(SRC["heldout_pinned"].encode()).hexdigest()=="c9f10464dff26a00c48260ace364f295ae3eddc5f7bc18a708cdea38700475c4"
BOOT="import json,os,sys,types\ns=json.loads(os.environ['AQ16B_SOURCES']);m=types.ModuleType('dashboard_pinned');sys.modules['dashboard_pinned']=m;exec(compile(s['dashboard_pinned'],'dashboard_pinned.py','exec'),m.__dict__);exec(compile(s['interval_dashboard'],'interval_dashboard.py','exec'))"
def load(n):
    if "AQ16B_FIXTURES" in os.environ:return json.loads(os.environ["AQ16B_FIXTURES"])[n]
    return json.loads(Path(__file__).with_name(n+".json").read_text())
def req():return {"schema":"aq16-interval-dashboard-v1","title":"Fixed scientific comparison","heldout":{"label":"Selection and holdout","status":"available","receipt":load("aq07b-receipt")},"bounds":{"label":"Correlation interval","status":"available","receipt":load("aq08b-receipt")}}
def invoke(q,raw=False):
    cmd=[sys.executable,"-c",BOOT] if "AQ16B_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("interval_dashboard.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),env=dict(os.environ,AQ16B_SOURCES=json.dumps(SRC)),capture_output=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def elements(s,tag,kind):
    return [x for x in E.fromstring(s).findall(".//{http://www.w3.org/2000/svg}"+tag) if x.attrib.get("data-kind")==kind]
class Tables(HTMLParser):
    def __init__(self):super().__init__();self.rows={};self.active=None;self.cell=False
    def handle_starttag(self,t,a):
        a=dict(a)
        if t=="tr" and "data-key" in a:self.active=a["data-key"];self.rows[self.active]=[]
        if t in ("td","th") and self.active is not None:self.cell=True;self.rows[self.active].append("")
    def handle_data(self,v):
        if self.cell:self.rows[self.active][-1]+=v
    def handle_endtag(self,t):
        if t in ("td","th"):self.cell=False
        if t=="tr":self.active=None
class TestIntervalDashboard(unittest.TestCase):
    def test_heldout_geometry_and_exact_table(self):
        q=req();rc,o=invoke(q);self.assertEqual(rc,0,o);r=q["heldout"]["receipt"]
        a,b=r["selection_metrics"],r["holdout_metrics"]
        cov=elements(o["heldout_svg"],"rect","coverage");loss=elements(o["heldout_svg"],"rect","mean-loss")
        self.assertEqual(len(cov),2);self.assertEqual(len(loss),2)
        high=max(F(a["mean_loss"]),F(b["mean_loss"])) or F(1)
        for i,m in enumerate((a,b)):
            self.assertLessEqual(abs(F(cov[i].attrib["width"])-300*F(m["coverage"])),F(1,1000))
            self.assertLessEqual(abs(F(loss[i].attrib["width"])-300*F(m["mean_loss"])/high),F(1,1000))
        h=Tables();h.feed(o["html"])
        self.assertEqual(h.rows["heldout-coverage"],["Coverage",a["coverage"],b["coverage"],r["holdout_minus_selection"]["coverage"],"unitless"])
        self.assertEqual(h.rows["heldout-mean-loss"],["Mean weighted loss",a["mean_loss"],b["mean_loss"],r["holdout_minus_selection"]["mean_loss"],"loss units per observation"])
        self.assertIn(r["policy_lock_sha256"],o["text"])
    def test_bounds_intervals_geometry_and_crossing(self):
        q=req();rc,o=invoke(q);self.assertEqual(rc,0,o);r=q["bounds"]["receipt"]
        a=F(r["variance_range_exact"]["minimum"]);b=F(r["variance_range_exact"]["maximum"]);k=F(r["k_exact"]);d=F(r["difference_exact"])
        high=max(b,k*k*b,d*d) or F(1)
        iv=elements(o["bounds_svg"],"line","interval");self.assertEqual(len(iv),2)
        for i,(lo,hi) in enumerate(((a,b),(k*k*a,k*k*b))):
            self.assertLessEqual(abs(F(iv[i].attrib["x1"])-(170+300*lo/high)),F(1,1000))
            self.assertLessEqual(abs(F(iv[i].attrib["x2"])-(170+300*hi/high)),F(1,1000))
        m=elements(o["bounds_svg"],"line","margin")[0]
        self.assertLessEqual(abs(F(m.attrib["x1"])-(170+300*d*d/high)),F(1,1000))
        h=Tables();h.feed(o["html"]);self.assertEqual(h.rows["bounds-variance"],["Variance",r["variance_range_exact"]["minimum"],r["variance_range_exact"]["maximum"],"m²"])
        self.assertEqual(h.rows["bounds-crossing"],["Threshold crossing rho",r["threshold_crossing_rho_exact"],"unitless"])
        self.assertIn("below, equal, above",o["text"])
    def test_missing_refused_and_hostile_labels(self):
        q=req();q["title"]='<script>alert(1)</script>';q["heldout"]={"label":"<img src=x>","status":"missing","reason":"No receipt"};q["bounds"]={"label":"A & B","status":"refused","reason":"Producer refused"}
        rc,o=invoke(q);self.assertEqual(rc,0);self.assertIsNone(o["heldout_svg"]);self.assertIsNone(o["bounds_svg"])
        self.assertIn("Missing",o["html"]);self.assertIn("Refused",o["html"]);self.assertNotIn("<script",o["html"]);self.assertNotIn("<img",o["html"]);self.assertIn("&lt;script&gt;",o["html"])
    def test_static_semantics(self):
        q=req();rc,o=invoke(q);self.assertEqual(rc,0);self.assertIn("@media print",o["html"]);self.assertIn('lang="en"',o["html"])
        self.assertIn('scope="col"',o["html"]);self.assertIn("<caption>",o["html"])
        self.assertIn("aria-labelledby",o["heldout_svg"]);self.assertIn("aria-labelledby",o["bounds_svg"])
    def test_actual_zero_coverage_heldout(self):
        q={"schema":"aq07-heldout-policy-v1","selection":[{"id":"syn_a","probability":.5,"event":0}],"holdout":[{"id":"syn_b","probability":.5,"event":1}],
            "candidate_policies":[{"low":0,"high":None}],"selection_min_coverage":0,"loss":{"false_positive":1,"false_negative":1,"abstain":0}}
        p=subprocess.run([sys.executable,"-c",SRC["heldout_pinned"]],input=json.dumps(q).encode(),capture_output=True,check=True,timeout=20)
        d=req();d["heldout"]["receipt"]=json.loads(p.stdout);rc,o=invoke(d);self.assertEqual(rc,0,o)
        h=Tables();h.feed(o["html"]);self.assertEqual(h.rows["heldout-error"],["Covered error","Undefined","Undefined","Undefined","unitless"])
        self.assertEqual([n.attrib["width"] for n in elements(o["heldout_svg"],"rect","mean-loss")],["0.000","0.000"])
    def test_heldout_tamper(self):
        for change in [lambda r:r.update(holdout_policy_evaluations=2),lambda r:r["policy_lock"].update(low="1/3"),lambda r:r["holdout_metrics"].update(covered_error="0"),lambda r:r["holdout_minus_selection"].update(mean_loss="0"),lambda r:r.update(selected_policy_index=1),lambda r:r["selection_candidates"][0].update(coverage_feasible=True)]:
            q=req();change(q["heldout"]["receipt"]);self.assertEqual(invoke(q)[0],2)
    def test_bounds_tamper(self):
        for change in [lambda r:r.update(threshold_crossing_rho_exact="0/1"),lambda r:r.update(possible_relations=["above"]),lambda r:r["variance_range_exact"].update(minimum="0/1"),lambda r:r["endpoints"][0].update(receipt_sha256="0"*64),lambda r:r["endpoint_receipts"][0].update(variance_exact="0/1"),lambda r:r.update(unit="cm")]:
            q=req();change(q["bounds"]["receipt"]);self.assertEqual(invoke(q)[0],2)
    def test_actual_maximum_heldout_and_degenerate_interval(self):
        q={"schema":"aq07-heldout-policy-v1","selection":[{"id":"syn_a"+str(i),"probability":i%16/16,"event":i%2} for i in range(10000)],"holdout":[{"id":"syn_b"+str(i),"probability":i%16/16,"event":(i+1)%2} for i in range(10000)],
            "candidate_policies":[{"low":i/128,"high":1} for i in range(128)],"selection_min_coverage":0,"loss":{"false_positive":1,"false_negative":1,"abstain":1}}
        p=subprocess.run([sys.executable,"-c",SRC["heldout_pinned"]],input=json.dumps(q).encode(),capture_output=True,check=True,timeout=20)
        d=req();d["heldout"]["receipt"]=json.loads(p.stdout)
        self.assertEqual(len(d["heldout"]["receipt"]["selection_candidates"]),128)
        b=d["bounds"]["receipt"];first=b["endpoint_receipts"][0]
        witness=copy.deepcopy(b["endpoints"][0]);witness["bound"]="upper"
        b["endpoint_receipts"][1]=copy.deepcopy(first);b["endpoints"][1]=witness
        b["rho_interval_exact"]["upper"]=b["rho_interval_exact"]["lower"]
        b["variance_range_exact"]["minimum"]=b["variance_range_exact"]["maximum"]
        b["covariance_range_exact"]["maximum"]=b["covariance_range_exact"]["minimum"]
        b["slack_range_exact"]["maximum"]=b["slack_range_exact"]["minimum"]
        b["possible_relations"]=["below"];b["robust_relation"]="below";b["threshold_crossing_rho_exact"]=None
        rc,o=invoke(d);self.assertEqual(rc,0,o)
        iv=elements(o["bounds_svg"],"line","interval")
        self.assertTrue(all(n.attrib["x1"]==n.attrib["x2"] for n in iv))
        self.assertIn("No isolated crossing",o["text"])
    def test_boundary_and_determinism(self):
        q=req();q["heldout"]["receipt"]["holdout_metrics"]["count"]=10001;self.assertEqual(invoke(q)[0],2)
        q=req();q["bounds"]["label"]="x"*101;self.assertEqual(invoke(q)[0],2)
        self.assertEqual(invoke('{"schema":"a","schema":"b"}',True)[0],2)
        self.assertEqual(invoke("x"*(2*1024*1024+1),True)[0],2)
        self.assertEqual(invoke(req()),invoke(req()))
if __name__=="__main__":unittest.main()
