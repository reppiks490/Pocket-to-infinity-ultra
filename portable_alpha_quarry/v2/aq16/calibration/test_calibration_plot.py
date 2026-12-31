import json,sys,subprocess,unittest,hashlib,copy,random,pathlib
from fractions import Fraction as F
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
def source(name):
    return FILES[name] if "FILES" in globals() else pathlib.Path(__file__).with_name(name).read_text(encoding="utf-8")
def call(src,data,*args):
    raw=data if isinstance(data,bytes) else json.dumps(data).encode()
    p=subprocess.run([sys.executable,"-I","-B","-c",src,*args],input=raw,capture_output=True,timeout=10)
    return p.returncode,p.stdout
def paired(req):
    cal=source("calibration_pinned.py").encode(); pair=source("paired_pinned.py")
    assert hashlib.sha256(cal).hexdigest()=="f45bc4a3cccbf4b2404878cdfa5f1ec0d93e02b54f96c5dad9bddfa2f9779890"
    assert hashlib.sha256(pair.encode()).hexdigest()=="0d13c27668f9d33c39787231aee0a10da2971c0720918e6a3c527af63332dac6"
    rc,b=call("CALIBRATION_BYTES="+repr(cal)+"\n"+pair,req);assert rc==0,b
    return json.loads(b)
def render(data,fmt="json"):
    return call(source("calibration_plot.py"),data,fmt)
def sample(edges=None,policy="include"):
    return {"edges":edges or [0,.25,.5,.75,1],"empty_bins":policy,"observations":[{"candidate":0,"baseline":1,"event":0},{"candidate":.25,"baseline":.5,"event":1},{"candidate":1,"baseline":0,"event":1}]}
NS="{http://www.w3.org/2000/svg}"
class Tests(unittest.TestCase):
    def test_geometry(self):
        receipt=paired(sample()); rc,raw=render(receipt,"svg");self.assertEqual(rc,0)
        root=ET.fromstring(raw); self.assertEqual(root.get("role"),"img")
        self.assertEqual(len(root.findall(".//"+NS+"line[@data-reference='perfect']")),2)
        markers={e.get("data-side")+":"+e.get("data-bin"):e for e in root.iter() if e.get("data-side")}
        for s,offset in (("candidate",0),("baseline",400)):
            for b in receipt[s]["bins"]:
                key=s+":"+str(b["index"])
                if b["count"]==0:self.assertNotIn(key,markers);continue
                e=markers[key]; x=62+300*F(b["mean_probability"]);y=350+offset-300*F(b["event_rate"])
                self.assertLessEqual(abs(F(e.get("data-x"))-x),F("0.0005"))
                self.assertLessEqual(abs(F(e.get("data-y"))-y),F("0.0005"))
                if s=="candidate":
                    self.assertEqual(e.tag,NS+"circle");self.assertEqual(e.get("cx"),e.get("data-x"));self.assertEqual(e.get("cy"),e.get("data-y"))
                else:
                    self.assertEqual(e.tag,NS+"rect");self.assertEqual(F(e.get("x"))+4,F(e.get("data-x")));self.assertEqual(F(e.get("y"))+4,F(e.get("data-y")))
        self.assertEqual(len(markers),6)
    def test_exact_table(self):
        r=paired(sample());rc,b=render(r);self.assertEqual(rc,0);d=json.loads(b)
        self.assertEqual(d["candidate"][1]["mean_probability"],"1/4")
        self.assertEqual(d["candidate"][2]["state"],"undefined")
        self.assertIsNone(d["candidate"][2]["event_rate"])
        self.assertEqual(d["baseline"][2]["event_rate"],"1")
        rc,b=render(r,"html");self.assertEqual(rc,0); h=b.decode()
        self.assertIn('<caption>Candidate: exact bin values</caption>',h)
        self.assertIn('<th scope="col">Count</th>',h)
        self.assertIn("undefined",h);self.assertIn("1/4",h);self.assertNotIn("<script",h)
        rc,b=render(r,"text");self.assertEqual(rc,0);self.assertIn("undefined",b.decode())
    def test_independent_oracle(self):
        rng=random.Random(1607)
        for _ in range(10):
            req=sample();req["observations"]=[{"candidate":rng.randrange(9)/8,"baseline":rng.randrange(9)/8,"event":rng.randrange(2)} for _ in range(25)]
            rc,b=render(paired(req));self.assertEqual(rc,0); d=json.loads(b)
            for s in ("candidate","baseline"):
                for i,bin in enumerate(d[s]):
                    lo,hi=F(i,4),F(i+1,4)
                    rows=[(F(str(r[s])),r["event"]) for r in req["observations"] if lo<=F(str(r[s]))<hi or hi==1 and r[s]==1]
                    self.assertEqual(bin["count"],len(rows))
                    if rows:
                        self.assertEqual(F(bin["mean_probability"]),sum(p for p,y in rows)/len(rows))
                        self.assertEqual(F(bin["event_rate"]),F(sum(y for p,y in rows),len(rows)))
                    else:self.assertEqual(bin["state"],"undefined")
    def test_boundary(self):
        r=paired(sample([i/50 for i in range(51)]));rc,b=render(r);self.assertEqual(rc,0)
        self.assertEqual(len(json.loads(b)["candidate"]),50)
        r=paired(sample(policy="omit"));self.assertEqual(render(r)[0],2)
        self.assertEqual(render(paired(sample([0,1],"omit")))[0],0)
    def test_refusals(self):
        r=paired(sample())
        mut=[("count",0),("event_rate","45/2"),("scope","population"),("candidate_raw_brier","<script>")]
        for k,v in mut:
            m=copy.deepcopy(r);m[k]=v;self.assertEqual(render(m)[0],2,k)
        for k,v in [("mean_probability","1/2"),("event_rate","2/3"),("count",True),("index",7),("lower","1/9"),("upper_inclusive",True),("weighted_raw_brier","bad")]:
            m=copy.deepcopy(r);m["candidate"]["bins"][0][k]=v;self.assertEqual(render(m)[0],2,k)
        m=copy.deepcopy(r);m["candidate"]["bins"][2]["event_rate"]="0";self.assertEqual(render(m)[0],2)
        for raw in (b"NaN",b'{"a":1,"a":2}',b" "*524289,b"{"):
            self.assertEqual(render(raw)[0],2)
        self.assertEqual(render(r,"x")[0],2)
if __name__=="__main__":unittest.main()
