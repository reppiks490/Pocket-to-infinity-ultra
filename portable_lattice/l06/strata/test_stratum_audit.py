"""Synthetic exact-rate and CLI validation for fixed standardization."""
import copy
from fractions import Fraction
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from portable_lattice.l06.strata import stratum_audit as subject

FILE=Path(__file__).with_name("example.json")
def req():return json.loads(FILE.read_bytes())
def cli(value):
    raw=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run([sys.executable,"-m","portable_lattice.l06.strata.stratum_audit"],
                          input=raw,capture_output=True,check=False)
def f(n,d):return {"numerator":n,"denominator":d}
def stratum(id,rows):return {"stratum_id":id,"rows":rows}
def metric(out,state,column="value"):
    return next(row for row in out["columns"] if row["column"]==column)["metrics"][state]
class StandardizeTests(unittest.TestCase):
    def test_simpson_witness_and_cli(self):
        raw=FILE.read_bytes(); cp=cli(raw)
        self.assertEqual(cp.returncode,0,cp.stderr)
        self.assertEqual(cp.stdout,cli(raw).stdout)
        r=json.loads(cp.stdout)
        u=metric(r,"unobserved")
        self.assertEqual(u["pooled"]["before"],f(4,13))
        self.assertEqual(u["pooled"]["after"],f(8,13))
        self.assertEqual(u["standardized"]["before"],f(11,20))
        self.assertEqual(u["standardized"]["after"],f(2,5))
        self.assertEqual((u["pooled"]["direction"],u["standardized"]["direction"]),("increased","decreased"))
        self.assertTrue(u["true_reversal"])
        self.assertTrue(metric(r,"observed")["true_reversal"])
        self.assertEqual(r["zero_weight_strata"],["zero"])
        self.assertTrue(r["standardization_available"])
        self.assertFalse(r["causal_effect_verified"])
        self.assertFalse(r["source_completeness_verified"])
        self.assertTrue(all(r["conservation"].values()))
        zero=next(x for x in r["strata"] if x["stratum_id"]=="zero")
        self.assertEqual(zero["before"]["column_counts"][0]["absent"],1)

    def test_positive_weight_empty_and_zero_weight_empty(self):
        x=req();x["before"][0]["rows"]=[]
        r=subject.audit(**x)
        self.assertFalse(r["standardization_available"])
        self.assertEqual(r["unavailable_positive_weight_strata"],[{"stratum_id":"A","before_empty":True,"after_empty":False}])
        for k in subject.STATES:
            m=metric(r,k)
            self.assertIsNone(m["standardized"]["before"]);self.assertIsNone(m["standardized"]["after"])
            self.assertEqual(m["standardized"]["direction"],"unavailable")
            self.assertIsNone(m["true_reversal"])
        x=req();x["before"][2]["rows"]=[];x["after"][2]["rows"]=[]
        r=subject.audit(**x)
        self.assertTrue(r["standardization_available"])
        self.assertEqual(metric(r,"unobserved")["standardized"]["before"],f(11,20))

    def test_both_empty_and_flat_direction(self):
        r=subject.audit(["x"],[stratum("a",[])],[stratum("a",[])],[{"stratum_id":"a","weight":1}])
        self.assertIsNone(metric(r,"absent","x")["pooled"]["before"])
        self.assertIsNone(metric(r,"absent","x")["true_reversal"])
        r=subject.audit(["x"],[stratum("a",[{}])],[stratum("a",[{}])],[{"stratum_id":"a","weight":1}])
        m=metric(r,"absent","x")
        self.assertEqual(m["pooled"]["direction"],"unchanged")
        self.assertFalse(m["true_reversal"])

    def test_order_independence(self):
        x=req();a=subject.audit(**x)
        for k in ("before","after","weights"):x[k].reverse()
        self.assertEqual(a,subject.audit(**x))

    def test_exact_fraction_randomized(self):
        rng=random.Random(6106)
        for _ in range(100):
            before=[];after=[];weights=[]
            for k in range(4):
                id=str(k)
                def sample():
                    return [rng.choice([{},{"x":None},{"x":"present"}]) for _ in range(rng.randint(1,8))]
                before.append(stratum(id,sample()));after.append(stratum(id,sample()))
                weights.append({"stratum_id":id,"weight":rng.randint(1,5)})
            r=subject.audit(["x"],before,after,weights)
            for state in subject.STATES:
                def count(rows):
                    return sum((("x" not in x) if state=="absent" else
                                ("x" in x and x["x"] is None) if state=="null" else
                                ("x" in x and x["x"] is not None) if state=="observed" else
                                ("x" not in x or x["x"] is None)) for x in rows)
                total=sum(z["weight"] for z in weights)
                for label,side in (("before",before),("after",after)):
                    exact=sum(Fraction(w["weight"]*count(x["rows"]),total*len(x["rows"])) for w,x in zip(weights,side))
                    crude=Fraction(sum(count(x["rows"]) for x in side),sum(len(x["rows"]) for x in side))
                    m=metric(r,state,"x")
                    self.assertEqual(m["standardized"][label],f(exact.numerator,exact.denominator))
                    self.assertEqual(m["pooled"][label],f(crude.numerator,crude.denominator))

    def test_invalid_cli(self):
        bad=[]
        for label,value in [("columns",[]),("columns",["x","x"]),("columns",["x"]*33),("before",{}),
                            ("after",[]),("weights",[]),("extra",1)]:
            x=req();x[label]=value;bad.append(json.dumps(x).encode())
        for side,key,value in [("before","stratum_id","not_matching"),("before","stratum_id",""),
                               ("after","rows",[{"value":[]}]),("weights","weight",True),
                               ("weights","weight",-1),("weights","weight",1000001),
                               ("weights","stratum_id","other"),("before","rows",[{}]*1001)]:
            x=req();x[side][0][key]=value;bad.append(json.dumps(x).encode())
        for side in ("before","after","weights"):
            x=req();x[side].append(copy.deepcopy(x[side][0]));bad.append(json.dumps(x).encode())
        x=req()
        for w in x["weights"]:w["weight"]=0
        bad.append(json.dumps(x).encode())
        x=req();x["before"][0]["rows"]=[{}]*600;x["before"][1]["rows"]=[{}]*600
        bad.append(json.dumps(x).encode())
        bad += [b'{"columns":[],"columns":[]}',b'\xff',b'{"columns":NaN}',b' '*(subject.MAX_BYTES+1)]
        for raw in bad:
            with self.subTest(raw=raw[:80]):
                cp=cli(raw)
                self.assertEqual((cp.returncode,cp.stdout),(2,b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
