"""Actual paired cross-language mathematical projection and Fraction oracle."""
from fractions import Fraction
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
STATES=("absent","null","observed","unobserved")
def stratum(id,rows):return {"stratum_id":id,"rows":rows}
def weight(id,w):return {"stratum_id":id,"weight":w}
def spec(b,a,w,columns=None):
    return {"columns":["x"] if columns is None else columns,"before":b,"after":a,"weights":w}
def raw(value):return json.dumps(value,ensure_ascii=True,separators=(",",":")).encode()
def js(data):
    return subprocess.run(["node",str(HERE/"cli.mjs")],input=data,capture_output=True,cwd=ROOT,check=False)
def py(data):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l06.strata.stratum_audit"],
                          input=data,capture_output=True,cwd=ROOT,check=False)
def projection(value):
    # Exact math/metadata projection, excluding Python-specific full L06 report hashes.
    for row in value["strata"]:
        for side in ("before","after"):row[side].pop("source_report_sha256")
    return value
def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
def pair(data):
    j,p=js(data),py(data)
    if j.returncode or p.returncode:raise AssertionError((j.stderr,p.stderr))
    result=json.loads(j.stdout)
    assert canonical(result)==canonical(projection(json.loads(p.stdout)))
    return result
def metric(r,k,column="x"):
    return next(x for x in r["columns"] if x["column"]==column)["metrics"][k]
def ratio(v):
    return None if v is None else Fraction(v["numerator"],v["denominator"])

class StrataTests(unittest.TestCase):
    def test_sample(self):
        data=(HERE/"example.json").read_bytes()
        j=js(data)
        self.assertEqual(j.returncode,0,j.stderr)
        self.assertEqual(j.stdout,js(data).stdout)
        r=pair(data)
        m=metric(r,"unobserved","value")
        self.assertEqual(ratio(m["pooled"]["before"]),Fraction(4,13))
        self.assertEqual(ratio(m["pooled"]["after"]),Fraction(8,13))
        self.assertEqual(ratio(m["standardized"]["before"]),Fraction(11,20))
        self.assertEqual(ratio(m["standardized"]["after"]),Fraction(2,5))
        self.assertTrue(m["true_reversal"])

    def test_generated_actual_pairs(self):
        rng=random.Random(606)
        for iteration in range(110):
            names=[str(i) for i in range(rng.randrange(1,6))]
            def rows():
                return [{k:rng.choice([None,False,True,0,1.0,-2.3,"π"]) for k in ("x","y","z") if rng.randrange(2)}
                        for _ in range(rng.randrange(8))]
            b=[stratum(n,rows()) for n in names];a=[stratum(n,rows()) for n in names]
            w=[weight(n,rng.randrange(6)) for n in names]
            if not any(x["weight"] for x in w):w[0]["weight"]=1
            rng.shuffle(a);rng.shuffle(w)
            pair(raw(spec(b,a,w,["x","y"])))

    def test_boundary_bigint_and_empty_pairs(self):
        primes=[71,73,79,83,89,97,101,103,107,109]
        b=[stratum(str(n),[{}]+[{"x":0}]*(n-1)) for n in primes]
        a=[stratum(str(n),[{"x":None}]+[{"x":True}]*(n-1)) for n in primes]
        r=pair(raw(spec(b,a,[weight(str(n),1) for n in primes])))
        exact=sum(Fraction(1,len(primes)*n) for n in primes)
        self.assertGreater(exact.denominator,2**53)
        self.assertEqual(ratio(metric(r,"absent")["standardized"]["before"]),exact)
        cases=[
          spec([stratum("a",[])],[stratum("a",[])],[weight("a",1)]),
          spec([stratum("a",[])],[stratum("a",[{}])],[weight("a",1)]),
          spec([stratum("a",[{}]),stratum("z",[])],[stratum("a",[{"x":None}]),stratum("z",[])],[weight("a",1),weight("z",0)]),
          spec([stratum("a",[{}]*1000)],[stratum("a",[{"x":0}]*1000)],[weight("a",1000000)]),
          spec([stratum("\uFEFF",[{"x":0.0}])],[stratum("\uFEFF",[{"x":1e-7}])],[weight("\uFEFF",1)]),
          spec([stratum("π"*64,[{"x":9007199254740991}])],[stratum("π"*64,[{"x":-9007199254740991}])],[weight("π"*64,1)]),
          spec([stratum("a",[{"__proto__":None}])],[stratum("a",[{"__proto__":True}])],[weight("a",1)],["__proto__"]),
          spec([stratum("a",[{"x":1e+20}])],[stratum("a",[{"x":1.0}])],[weight("a",1)]),
        ]
        for case in cases:pair(raw(case))

    def test_independent_fraction_oracle(self):
        rng=random.Random(1234)
        for _ in range(80):
            b=[];a=[];w=[]
            for i in range(4):
                id=str(i)
                b.append(stratum(id,[rng.choice([{},{"x":None},{"x":1}]) for _ in range(rng.randint(1,10))]))
                a.append(stratum(id,[rng.choice([{},{"x":None},{"x":1}]) for _ in range(rng.randint(1,10))]))
                w.append(weight(id,rng.randrange(1,10)))
            r=json.loads(js(raw(spec(b,a,w))).stdout)
            for state in STATES:
                def count(rows):
                    return sum(("x" not in x if state=="absent" else
                               "x" in x and x["x"] is None if state=="null" else
                               "x" in x and x["x"] is not None if state=="observed" else
                               "x" not in x or x["x"] is None) for x in rows)
                total=sum(x["weight"] for x in w)
                for label,side in (("before",b),("after",a)):
                    exact=sum(Fraction(x["weight"]*count(s["rows"]),total*len(s["rows"])) for x,s in zip(w,side))
                    crude=Fraction(sum(count(s["rows"]) for s in side),sum(len(s["rows"]) for s in side))
                    self.assertEqual(ratio(metric(r,state)["standardized"][label]),exact)
                    self.assertEqual(ratio(metric(r,state)["pooled"][label]),crude)

    def test_paired_negative_strict_lexical(self):
        good=spec([stratum("a",[{"x":1}])],[stratum("a",[{}])],[weight("a",1)])
        bad=[b'{"columns":[],"columns":[]}',b'\xff',b'{"columns":NaN}',b' '*(2097152+1),
             b'\xef\xbb\xbf'+raw(good)]
        for k,v in [("columns",[]),("columns",["x","x"]),("before",{}),("after",[]),("weights",[]),("extra",0)]:
            bad.append(raw({**good,k:v}))
        for w in (True,-1,0,1000001,1.0):
            bad.append(raw(spec(good["before"],good["after"],[weight("a",w)])))
        bad.append(raw(good).replace(b'"weight":1',b'"weight":1e0'))
        bad.append(raw(good).replace(b'"weight":1',b'"weight":01'))
        bad.append(raw(good).replace(b'"x":1',b'"x":9007199254740992'))
        bad.append(raw(good).replace(b'"x":1',b'"x":1e309'))
        bad.append(raw(spec([stratum("a",[{}]*1001)],good["after"],good["weights"])))
        bad.append(raw(spec([stratum("a",[{"x":[]}])],good["after"],good["weights"])))
        bad.append(raw(spec([stratum("a",[{"x":"\ud800"}])],good["after"],good["weights"])))
        bad.append(raw(spec([stratum("a",[{}])],[stratum("b",[{}])],good["weights"])))
        bad.append(raw(spec(good["before"]*2,good["after"],good["weights"])))
        bad.append(raw(spec(good["before"],good["after"],good["weights"]*2)))
        for data in bad:
            for invoke in (js,py):
                p=invoke(data);self.assertEqual((p.returncode,p.stdout),(2,b""))
                self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
