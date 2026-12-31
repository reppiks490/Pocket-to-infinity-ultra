"""Synthetic accessible comparison tests with independent arithmetic and markup parsing."""
import copy
from fractions import Fraction
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from portable_lattice.l13.delta import dictionary_delta as subject

FILE=Path(__file__).with_name("example.json")
def req():return json.loads(FILE.read_bytes())
def cli(value):
    raw=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run([sys.executable,"-m","portable_lattice.l13.delta.dictionary_delta"],
                          input=raw,capture_output=True,check=False)
def field(name="x",**kw):return dict(name=name,type="string",description="desc",required=True,**kw)
def counts(column,a,n,o):return dict(column=column,absent=a,null=n,observed=o,denominator=a+n+o)
def snapshot(name,a,n,o):
    return {"fields":[field(name)],"column_counts":[counts(name,a,n,o)]}
def get(report,name):
    return next(r for r in report["fields"] if r["field"]==name)
def ratio(n,d):return {"numerator":n,"denominator":d}
class Parser(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True)
        self.start=[];self.data=[];self.feed(text);self.close()
    def handle_starttag(self,t,attrs):self.start.append((t,dict(attrs)))
    def handle_data(self,d):self.data.append(d)

class DeltaTests(unittest.TestCase):
    def test_actual_cli_and_exact_semantics(self):
        raw=FILE.read_bytes();cp=cli(raw)
        self.assertEqual(cp.returncode,0,cp.stderr)
        self.assertEqual(cp.stdout,cli(raw).stdout)
        r=json.loads(cp.stdout)
        self.assertEqual(r["counts"],{"common":1,"introduced":1,"removed":1})
        self.assertFalse(r["migration_authorized"])
        self.assertFalse(r["declared_type_validity_verified"])
        t=get(r,"temperature")
        self.assertEqual(t["status"],"common")
        self.assertEqual(t["declared_changed_fields"],["type","unit","description","required"])
        self.assertEqual(t["observed_metrics"]["absent"]["before"]["fraction"],ratio(1,4))
        self.assertEqual(t["observed_metrics"]["absent"]["after"]["fraction"],ratio(0,1))
        self.assertEqual(t["observed_metrics"]["absent"]["direction"],"decreased")
        self.assertEqual(t["observed_metrics"]["null"]["direction"],"unchanged")
        self.assertEqual(t["observed_metrics"]["nonnull"]["direction"],"increased")
        self.assertEqual(get(r,"old")["observed_metrics"]["absent"]["after"]["availability"],"field_unavailable")
        self.assertEqual(get(r,"new")["status"],"introduced")
        for k in ("html","text"):
            self.assertEqual(r[k+"_sha256"],hashlib.sha256(r[k].encode()).hexdigest())
            self.assertIn("Field unavailable",r[k])
            self.assertIn("Declared metadata",r[k])
            self.assertIn("Observed availability",r[k])

    def test_no_rows_and_unit_presence(self):
        b=snapshot("x",0,0,0);a=snapshot("x",1,0,2)
        a["fields"][0]["unit"]=""
        r=get(subject.render(b,a),"x")
        self.assertEqual(r["declared_changed_fields"],["unit"])
        self.assertEqual(r["observed_metrics"]["null"]["before"]["availability"],"no_rows")
        self.assertEqual(r["observed_metrics"]["null"]["direction"],"unavailable")
        self.assertIsNone(r["observed_metrics"]["nonnull"]["before"]["fraction"])

    def test_escaping_accessibility_matching_plain_text(self):
        attack='</td><script>alert(1)</script><a href="javascript:x">click</a>'
        b=snapshot(attack,0,1,0);a=snapshot(attack,0,0,1)
        b["fields"][0]["description"]=attack
        a["fields"][0]["type"]="<iframe>"
        r=subject.render(b,a);p=Parser(r["html"])
        allowed={"html","head","meta","title","body","main","h1","h2","p","table","caption",
                 "thead","tbody","tr","th","td"}
        self.assertFalse(set(t for t,_ in p.start)-allowed)
        self.assertIn(("html",{"lang":"en"}),p.start)
        self.assertEqual(sum(t=="caption" for t,_ in p.start),2)
        self.assertTrue(any(t=="th" and a.get("scope")=="row" for t,a in p.start))
        self.assertTrue(any(t=="th" and a.get("scope")=="col" for t,a in p.start))
        self.assertIn(attack,p.data)
        self.assertIn(attack,r["text"])
        self.assertIn("<iframe>",p.data)
        self.assertIn("<iframe>",r["text"])
        self.assertNotIn("<script>",r["html"])
        for _,attrs in p.start:self.assertFalse(set(attrs)&{"style","onclick","onerror","href","src"})

    def test_independent_fraction_oracle(self):
        rng=random.Random(1313)
        for _ in range(100):
            b=[rng.randrange(15) for _ in range(3)];a=[rng.randrange(15) for _ in range(3)]
            r=get(subject.render(snapshot("x",*b),snapshot("x",*a)),"x")
            for i,k in enumerate(("absent","null","nonnull")):
                left=Fraction(b[i],sum(b)) if sum(b) else None
                right=Fraction(a[i],sum(a)) if sum(a) else None
                m=r["observed_metrics"][k]
                for side,exact in (("before",left),("after",right)):
                    self.assertEqual(m[side]["fraction"],None if exact is None else ratio(exact.numerator,exact.denominator))
                expected="unavailable" if left is None or right is None else "increased" if right>left else "decreased" if right<left else "unchanged"
                self.assertEqual(m["direction"],expected)

    def test_literal_names_and_input_order(self):
        x=req()
        a=subject.render(**x)
        for side in ("before","after"):
            x[side]["fields"].reverse()
            x[side]["column_counts"].reverse()
        b=subject.render(**x)
        # Original renderer receipt hash captures order, while comparison and display sort literal IDs.
        self.assertEqual(a["fields"],b["fields"])
        self.assertEqual(a["html"],b["html"])
        r=subject.render(snapshot("a",0,0,1),snapshot("A",0,0,1))
        self.assertEqual(r["counts"],{"common":0,"removed":1,"introduced":1})

    def test_invalid_cli(self):
        bad=[b'{"before":{},"before":{}}',b'\xff',b'{"before":NaN}',b' '*(subject.MAX_BYTES+1)]
        for label,data in (("before",{}),("after",{}),("extra",1)):
            x=req();x[label]=data;bad.append(json.dumps(x).encode())
        for side,kind,key,value in [
            ("before","fields","required",1),("before","fields","name",""),
            ("after","fields","description","bad\x1b"),("after","fields","description","x"*4097),
            ("before","fields","type",1),("after","fields","extra",1),
            ("before","column_counts","denominator",3),("before","column_counts","absent",-1),
            ("after","column_counts","observed",True),("after","column_counts","unobserved",7),
            ("after","column_counts","column","mismatch")]:
            x=req();x[side][kind][0][key]=value;bad.append(json.dumps(x).encode())
        x=req();x["before"]["fields"].append(copy.deepcopy(x["before"]["fields"][0]));bad.append(json.dumps(x).encode())
        x=req();x["before"]["column_counts"].append(copy.deepcopy(x["before"]["column_counts"][0]));bad.append(json.dumps(x).encode())
        x=req()
        x["before"]={"fields":[field(str(i)) for i in range(129)],
                     "column_counts":[counts(str(i),0,0,1) for i in range(129)]}
        bad.append(json.dumps(x).encode())
        x=req();x["before"]["column_counts"][0]["denominator"]=1000000001
        bad.append(json.dumps(x).encode())
        for raw in bad:
            p=cli(raw);self.assertEqual((p.returncode,p.stdout),(2,b""))
            self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
