"""Independent CLI and static HTML tests."""
import copy
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import unittest
import coverage_report as subject

HERE=Path(__file__).resolve().parent
def fixture():
    return json.loads((HERE/"example.json").read_bytes())
def cli(raw):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"coverage_report.py")],
                          input=raw,capture_output=True,check=False)
class Parse(HTMLParser):
    def __init__(self,s):
        super().__init__(convert_charrefs=True)
        self.elements=[]; self.data=[];self.feed(s);self.close()
    def handle_starttag(self,tag,attrs):
        self.elements.append((tag,dict(attrs)))
    def handle_data(self,data):
        self.data.append(data)
class ReportTest(unittest.TestCase):
    def test_sample_cli_and_hashes(self):
        raw=(HERE/"example.json").read_bytes()
        cp=cli(raw)
        self.assertEqual(cp.returncode,0,cp.stderr)
        self.assertEqual(cp.stdout,cli(raw).stdout)
        r=json.loads(cp.stdout)
        self.assertFalse(r["external_completeness_verified"])
        self.assertEqual(r["request_sha256"],hashlib.sha256(raw).hexdigest())
        for key in ("text","html"):
            self.assertIn("Observation-only",r[key])
            self.assertIn("Source completeness unverified",r[key])
            self.assertIn("UTC grid points",r[key])
            self.assertIn("Interval duration",r[key])
            self.assertEqual(r[key+"_sha256"],hashlib.sha256(r[key].encode()).hexdigest())
        self.assertEqual(r["grid_counts"]["observed_buckets"],2)
        self.assertEqual(r["grid_counts"]["missing_buckets"],4)
        self.assertEqual(r["interval_durations"]["union"],10)
        self.assertEqual(r["interval_durations"]["double_covered"],3)
        self.assertIn("Missing grid points",r["text"])
        self.assertIn("Overlap",r["text"])

    def test_escape_accessibility(self):
        req=fixture()
        malicious='</th><script>alert(1)</script><a href="javascript:bad">click</a>'
        for row in req["interval"]["intervals"]:
            if row["id"]=="left":
                row["id"]=malicious
        req["interval"]["intervals"].sort(key=lambda x:x["id"])
        for s in req["interval"]["segments"]:
            s["active_ids"]=sorted(malicious if x=="left" else x for x in s["active_ids"])
        r=subject.render(**req)
        p=Parse(r["html"])
        allowed={"html","head","meta","title","body","main","h1","h2","p","table","caption",
                 "thead","tbody","tr","th","td"}
        self.assertFalse(set(t for t,_ in p.elements)-allowed)
        self.assertIn(("html",{"lang":"en"}),p.elements)
        self.assertEqual(sum(t=="caption" for t,_ in p.elements),4)
        self.assertTrue(any(t=="th" and a.get("scope")=="row" for t,a in p.elements))
        self.assertTrue(any(t=="th" and a.get("scope")=="col" for t,a in p.elements))
        self.assertIn("&lt;script&gt;",r["html"])
        self.assertNotIn("<script>",r["html"])
        self.assertIn("alert(1)",r["text"])
        for _,attrs in p.elements:
            self.assertFalse(set(attrs)&{"src","href","style","onerror","onclick"})

    def test_rejects_corrupted_ledgers(self):
        mods=[
            ("grid","observed_buckets",3),("grid","missing_buckets",3),
            ("grid","duplicate_on_grid_observations",1),("grid","total_observations",8),
            ("grid","schema","wrong"),("grid","observation_only",1),
            ("grid","gap_ranges",[]),("grid","off_grid_points",[]),
            ("interval","peak_concurrency",3),("interval","conservation",{}),
            ("interval","durations",{}),("interval","counts",{}),
            ("interval","segments",[]),("interval","intervals",[]),
            ("interval","input_duration_accounting",{}),("interval","duration_by_concurrency",[]),
        ]
        raws=[]
        for section,k,v in mods:
            req=fixture();req[section][k]=v;raws.append(json.dumps(req).encode())
        req=fixture(); req["interval"]["segments"][0]["active_ids"]=["cross"];raws.append(json.dumps(req).encode())
        req=fixture(); req["grid"]["observed_points"][0]["timestamp"]="2026-01-01T00:00:01Z";raws.append(json.dumps(req).encode())
        req=fixture(); req["grid"]["observed_points"][0]["count"]=True;raws.append(json.dumps(req).encode())
        raws+=[b'{"grid":{},"grid":{},"interval":{}}',b'\xff',b'{"grid":NaN,"interval":{}}',b' '*(subject.MAX_BYTES+1)]
        for raw in raws:
            with self.subTest(raw=raw[:60]):
                cp=cli(raw)
                self.assertEqual((cp.returncode,cp.stdout),(2,b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"],"INVALID_INPUT")

    def test_empty_windows(self):
        req=fixture();g=req["grid"];g["end"]=g["start"]
        for k in ("expected_buckets","observed_buckets","missing_buckets","total_observations",
                  "duplicate_on_grid_observations","off_grid_observations","out_of_window_observations"):g[k]=0
        for k in ("observed_points","off_grid_points","out_of_window_points","gap_ranges"):g[k]=[]
        g["observed_fraction"]=None
        i=req["interval"];i["window"]=[0,0];i["segments"]=i["intervals"]=i["duration_by_concurrency"]=[]
        for k in i["durations"]:i["durations"][k]=0
        for k in i["counts"]:i["counts"][k]=0
        for k in i["input_duration_accounting"]:i["input_duration_accounting"][k]=0
        i["peak_concurrency"]=0
        r=subject.render(**req)
        self.assertIn("No expected grid points",r["text"])
        self.assertIn("Empty interval window",r["text"])

if __name__=="__main__":
    unittest.main()
