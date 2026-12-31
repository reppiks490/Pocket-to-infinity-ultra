"""Independent expected data, HTML semantics, and fixed actual CLI."""
import copy
import hashlib
import importlib
import json
import random
import itertools
from html.parser import HTMLParser
import subprocess
import sys
import unittest
from unittest.mock import patch

from portable_lattice.l03.grid_coverage import coverage
from portable_lattice.l09.interval_ledger import analyze
from portable_lattice.l18.frontier.frontier import audit as frontier_audit
d=importlib.import_module("portable_lattice.l19.exception-dossier.dossier")

def sha(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,
                                     separators=(",",":")).encode("ascii")).hexdigest()

def section(name, dimension, req, result):
    binding={"source_id":name,"dimension":dimension,"request":req}
    return {**binding,"source_binding_sha256":sha(binding),
            "receipt_sha256":None if result is None else sha(result)}

def fixture():
    grid={"start":"2026-01-01T00:00:00Z","end":"2026-01-01T00:00:06Z","step_seconds":2,
          "observations":["2026-01-01T00:00:00Z","2026-01-01T00:00:00Z",
                          "2026-01-01T00:00:02Z","2026-01-01T00:00:03Z"]}
    intervals={"window":[0,8],"intervals":[{"id":"a","start":0,"end":4},{"id":"b","start":2,"end":5}]}
    f={"group_id":"test <group>","claims":[]}
    for source,a,b in [("a <script>alert(1)</script>","0","1"),("b & c","1","2"),("c \"quote\"","2","3")]:
        f["claims"].append({"measurement_id":"m","window_start":grid["start"],"window_end":grid["end"],
                            "unit":"µm <x> & quoted","source_id":source,"revision_id":"r",
                            "lower":a,"upper":b})
    return {"grid":section("Points & <X>","utc_grid_points",grid,coverage(**grid)),
            "interval":section("Durations","caller_integer_duration_units",intervals,analyze(**intervals)),
            "frontier":section("Bounds","closed_measurement_bounds",f,frontier_audit(f))}

def cli(value,raw=False):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l19.exception-dossier.dossier"],
                          input=value if raw else json.dumps(value).encode(),capture_output=True)

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables=[];self.tags=[];self.headings=[];self.cur=None;self.capture=None;self.data=""
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
        if tag=="table":
            assert self.cur is None
            self.cur={"caption":None,"rows":[],"scopes":[]}
        elif tag=="tr":
            self.row=[]
        elif tag in ("caption","td","th"):
            self.capture=tag;self.data=""
            if tag=="th":self.cur["scopes"].append(dict(attrs).get("scope"))
    def handle_data(self,data):
        if self.capture:self.data+=data
    def handle_endtag(self,tag):
        if self.capture==tag:
            if tag=="caption":self.cur["caption"]=self.data
            else:self.row.append(self.data)
            self.capture=None
        elif tag=="tr":self.cur["rows"].append(self.row)
        elif tag=="table":self.tables.append(self.cur);self.cur=None

class DossierTests(unittest.TestCase):
    def test_fixed_math_and_distinct_units(self):
        r=d.report(fixture())
        m=r["machine"]
        self.assertEqual(m["grid"]["summary"]["expected_buckets"],3)
        self.assertEqual(m["grid"]["summary"]["observed_buckets"],2)
        self.assertEqual(m["grid"]["summary"]["missing_buckets"],1)
        self.assertEqual(m["grid"]["summary"]["duplicate_on_grid_observations"],1)
        self.assertEqual(m["interval"]["summary"]["gap"],3)
        self.assertEqual(m["interval"]["summary"]["union"],5)
        self.assertEqual(m["interval"]["summary"]["double_covered"],2)
        self.assertEqual(m["frontier"]["summary"]["maximum_compatible_sources"],2)
        self.assertEqual(m["frontier"]["summary"]["minimum_exclusion_cardinality"],1)
        self.assertEqual(m["frontier"]["summary"]["tied_maximum_region_count"],2)
        self.assertEqual(m["frontier"]["summary"]["upstream_full_intersection"],None)
        self.assertFalse(m["combined_score_available"])
        self.assertFalse(m["source_truth_verified"])
        self.assertEqual(r["machine_sha256"],sha(m))
        for k in ("html","text"):
            self.assertEqual(r[k+"_sha256"],hashlib.sha256(r[k].encode()).hexdigest())

    def test_accessible_html_and_text_independent_parse(self):
        r=d.report(fixture())
        p=Tables();p.feed(r["html"]);p.close()
        model=[t for key in ("grid","interval","frontier") for t in r["machine"][key]["tables"]]
        self.assertEqual(len(p.tables),len(model))
        for actual,expected in zip(p.tables,model):
            self.assertEqual(actual["caption"],expected["caption"])
            self.assertEqual(actual["rows"],[expected["headers"]]+expected["rows"])
            self.assertEqual(actual["scopes"],["col"]*len(expected["headers"])+["row"]*len(expected["rows"]))
            self.assertIn(expected["caption"],r["text"])
            for row in [expected["headers"]]+expected["rows"]:
                self.assertIn("\t".join(row),r["text"])
        allowed={"html","head","meta","title","style","body","main","h1","p","section","h2","table","caption","thead","tbody","tr","th","td"}
        self.assertTrue(all(tag in allowed for tag,_ in p.tags))
        self.assertFalse(any(k.startswith("on") or k in ("src","href","action") for _,attrs in p.tags for k in attrs))
        self.assertNotIn("<script>",r["html"])
        self.assertIn("&lt;script&gt;",r["html"])
        self.assertIn("<script>alert(1)</script>",r["text"])

    def test_unknown_is_not_known_zero(self):
        q=fixture()
        q["grid"]=section("Unknown grid","utc_grid_points",None,None)
        iv={"window":[0,0],"intervals":[]}
        q["interval"]=section("Zero interval","caller_integer_duration_units",iv,analyze(**iv))
        r=d.report(q)["machine"]
        self.assertEqual(r["grid"]["status"],"unavailable_not_supplied")
        self.assertIsNone(r["grid"]["summary"])
        self.assertEqual(r["interval"]["status"],"no_duration_window")
        self.assertEqual(r["interval"]["summary"]["window"],0)
        self.assertIsNone(r["interval"]["summary"]["covered_fraction"])
        self.assertEqual(r["interval"]["summary"]["gap"],0)
        q["frontier"]=section("Unknown frontier","closed_measurement_bounds",None,None)
        self.assertIsNone(d.report(q)["machine"]["frontier"]["summary"])

    def test_tamper_and_invalid_context(self):
        def bind(s):s["source_binding_sha256"]=sha({k:s[k] for k in ("source_id","dimension","request")})
        def unit(q):q["grid"]["dimension"]="caller_integer_duration_units";bind(q["grid"])
        def conflict(q):q["frontier"]["request"]["claims"][0]["unit"]="different";bind(q["frontier"])
        def duplicate(q):q["frontier"]["request"]["claims"].append(q["frontier"]["request"]["claims"][0]);bind(q["frontier"])
        def duplicated_interval(q):q["interval"]["request"]["intervals"].append(q["interval"]["request"]["intervals"][0]);bind(q["interval"])
        def duplicate_identity(q):q["grid"]["source_id"]=q["interval"]["source_id"];bind(q["grid"])
        def controls(q):q["grid"]["source_id"]="bad\u202e label";bind(q["grid"])
        def reassign(q):q["grid"]["source_id"]="new identity"
        def stale(q):q["grid"]["request"]["step_seconds"]=1;bind(q["grid"])
        def false_unknown(q):q["grid"]["request"]=None;bind(q["grid"])
        for mutate in (unit,conflict,duplicate,duplicated_interval,duplicate_identity,controls,reassign,stale,false_unknown,
                       lambda q:q["frontier"].update(receipt_sha256="0"*64),
                       lambda q:q["grid"].update(source_binding_sha256="0"*64),
                       lambda q:q["interval"].update(extra=True)):
            q=fixture();mutate(q)
            with self.subTest(mutation=mutate):
                p=cli(q)
                self.assertEqual(p.returncode,2,p.stdout[:1000])
                self.assertEqual(p.stdout,b"")
                self.assertEqual(set(json.loads(p.stderr)),{"error"})

    def test_witness_cap_and_conservation(self):
        q=fixture()
        rows=[{"id":str(x),"start":2*x,"end":2*x+1} for x in range(80)]
        iv={"window":[0,160],"intervals":rows}
        q["interval"]=section("D","caller_integer_duration_units",iv,analyze(**iv))
        r=d.report(q)["machine"]["interval"]
        self.assertEqual(r["summary"]["gap"],80)
        self.assertEqual(r["summary"]["union"],80)
        self.assertEqual(r["witness_counts"],{"total":80,"shown":d.MAX_WITNESSES,"omitted":80-d.MAX_WITNESSES})
        self.assertEqual(len(r["tables"][1]["rows"]),d.MAX_WITNESSES)

    def test_independent_seeded_math(self):
        rng=random.Random(1903)
        for case in range(60):
            q=fixture()
            def ts(n):return "2026-01-01T00:00:%02dZ"%n
            end=rng.randrange(0,20);step=rng.randrange(1,5)
            points=[rng.randrange(25) for _ in range(rng.randrange(25))]
            g={"start":ts(0),"end":ts(end),"step_seconds":step,"observations":[ts(i) for i in points]}
            q["grid"]=section("P","utc_grid_points",g,coverage(**g))
            expected=set(range(0,end,step));observed=expected.intersection(points)
            iv={"window":[0,end],"intervals":[]}
            for i in range(rng.randrange(10)):
                a,b=sorted((rng.randrange(-3,23),rng.randrange(-3,23)))
                iv["intervals"].append({"id":str(i),"start":a,"end":b})
            q["interval"]=section("D","caller_integer_duration_units",iv,analyze(**iv))
            multiplicities=[sum(x["start"]<=t<x["end"] for x in iv["intervals"]) for t in range(end)]
            f=q["frontier"]["request"]
            f["claims"]=[]
            bounds=[]
            for i in range(rng.randrange(2,7)):
                a,b=sorted((rng.randrange(-3,8),rng.randrange(-3,8)))
                bounds.append((a,b))
                f["claims"].append({"measurement_id":"m","window_start":ts(0),"window_end":ts(20),
                    "unit":"m","source_id":str(i),"revision_id":"r","lower":str(a),"upper":str(b)})
            q["frontier"]=section("F","closed_measurement_bounds",f,frontier_audit(f))
            subsets=[x for k in range(1,len(bounds)+1) for x in itertools.combinations(bounds,k)
                     if max(a for a,b in x)<=min(b for a,b in x)]
            maximum=max(map(len,subsets))
            m=d.report(q)["machine"]
            self.assertEqual((m["grid"]["summary"]["expected_buckets"],m["grid"]["summary"]["observed_buckets"]),(len(expected),len(observed)))
            self.assertEqual(m["grid"]["summary"]["missing_buckets"],len(expected)-len(observed))
            self.assertEqual(m["interval"]["summary"]["gap"],multiplicities.count(0))
            self.assertEqual(m["interval"]["summary"]["union"],sum(n>0 for n in multiplicities))
            self.assertEqual(m["interval"]["summary"]["double_covered"],sum(n>=2 for n in multiplicities))
            self.assertEqual(m["frontier"]["summary"]["maximum_compatible_sources"],maximum)
            self.assertEqual(m["frontier"]["summary"]["minimum_exclusion_cardinality"],len(bounds)-maximum)

    def test_explicit_frontier_disjoint_and_full_intersection(self):
        for pair,expected in [((("0","0"),("1","1")),"no_multi_source_compatibility"),
                              ((("0","1"),("1","2")),"all_supplied_bounds_compatible")]:
            q=fixture();f=q["frontier"]["request"];f["claims"]=f["claims"][:2]
            for c,(a,b) in zip(f["claims"],pair):c.update(lower=a,upper=b)
            q["frontier"]=section("F","closed_measurement_bounds",f,frontier_audit(f))
            m=d.report(q)["machine"]["frontier"]
            self.assertEqual(m["status"],expected)
            self.assertFalse(m["summary"]["source_truth_verified"])
            self.assertFalse(m["summary"]["actual_source_removal_performed"])

    def test_actual_cli_and_transport_limit(self):
        q=fixture();p=cli(q)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),d.report(q))
        payload=p.stdout
        for raw in (b'{"grid":null,"grid":null}',b'\xff',b'{"x":NaN}',b'{"x":1.0}',b" "*(d.MAX_INPUT+1)):
            p=cli(raw,raw=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,b"")
        self.assertLess(len(cli(q).stdout),d.MAX_OUTPUT)
        wire=json.dumps(q).encode()
        exact=cli(wire+b' '*(d.MAX_INPUT-len(wire)),raw=True)
        self.assertEqual(exact.returncode,0,exact.stderr)
        self.assertEqual(exact.stdout,payload)
        with patch.object(d,'MAX_OUTPUT',64):
            with self.assertRaises(d.Refused):d.report(q)

if __name__=="__main__":unittest.main()
