"""Independent actual paired CLI and brute-force tests."""
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
KEYS=("scope","known_eligibility_fixed","unknown_assignments_independent_by_assumption",
      "invitation_and_recorded_response_fixed","sharp_under_declared_assignment_assumptions",
      "probability_estimated","population_rate_estimated","causal_effect_verified",
      "source_completeness_verified","total_records","eligibility_counts","metrics")
METRICS={"eligible_complete":(False,{"complete"}),"invited_eligible_complete":(True,{"complete"}),
         "eligible_nonexcluded_recorded_response":(False,{"complete","partial"}),
         "invited_eligible_nonexcluded_recorded_response":(True,{"complete","partial"})}
def record(id,e,inv,s):
    return dict(id=id,eligibility=e,invited=inv,response_status=s,
                **({"exclusion_reason":"invalid_response"} if s=="excluded" else {}))
def raw(rows):
    return json.dumps({"records":rows},ensure_ascii=True,separators=(",",":")).encode()
def js(data):
    return subprocess.run(["node",str(HERE/"cli.mjs")],input=data,capture_output=True,check=False,cwd=ROOT)
def py(data):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l10.bounds.eligibility_bounds"],
                          input=data,capture_output=True,check=False,cwd=ROOT)
def projection(value):return {k:value[k] for k in KEYS}
def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
def compare_pair(data):
    j,p=js(data),py(data)
    if j.returncode or p.returncode:raise AssertionError((j.stderr,p.stderr))
    obj=json.loads(j.stdout)
    assert canonical(obj)==canonical(projection(json.loads(p.stdout)))
    return obj
def frac(f):return None if f is None else Fraction(f["numerator"],f["denominator"])

class JSBoundsTests(unittest.TestCase):
    def test_actual_sample(self):
        data=(HERE/"example.json").read_bytes()
        a=js(data)
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertEqual(a.stdout,js(data).stdout)
        self.assertEqual(canonical(json.loads(a.stdout)),canonical(projection(json.loads(py(data).stdout))))
        self.assertFalse(json.loads(a.stdout)["probability_estimated"])
        self.assertNotIn(b"unknown-complete",a.stdout)

    def test_generated_paired_actual_clis(self):
        rng=random.Random(10204)
        for i in range(110):
            rows=[]
            for j in range(rng.randrange(18)):
                e=rng.choice(["eligible","ineligible","unknown"]);inv=rng.choice([True,False])
                s=rng.choice(["complete","partial","none","excluded"]) if inv else "none"
                rows.append(record(f"r{i}-{j}",e,inv,s))
            compare_pair(raw(rows))

    def test_boundary_paired_actual_clis(self):
        cases=[[],[record("u","unknown",False,"none")],
               [record("u","unknown",True,"complete")],
               [record("u","unknown",True,"excluded")],
               [record("a","unknown",True,"complete"),record("b","unknown",True,"none")],
               [record("k","eligible",True,"none")],
               [record("π"*64,"unknown",True,"partial")],
               [record("\uFEFF","unknown",True,"none")],
               [record("__proto__","eligible",True,"complete"),record("constructor","unknown",True,"partial")],
               [{**record("n","unknown",False,"none"),"exclusion_reason":None}],
               [record(str(i),"unknown",i%2==0,"complete" if i%2==0 else "none") for i in range(5000)]]
        for rows in cases:compare_pair(raw(rows))

    def test_independent_brute_oracle(self):
        rng=random.Random(10013)
        for i in range(100):
            rows=[]
            for j in range(rng.randrange(9)):
                inv=rng.choice([True,False]);e=rng.choice(["eligible","ineligible","unknown"])
                s=rng.choice(["complete","partial","none","excluded"]) if inv else "none"
                rows.append(record(f"{i}/{j}",e,inv,s))
            out=json.loads(js(raw(rows)).stdout)["metrics"]
            known=[x for x in rows if x["eligibility"]=="eligible"]
            unknown=[x for x in rows if x["eligibility"]=="unknown"]
            for key,(only_inv,states) in METRICS.items():
                def classify(x):
                    d=int(not only_inv or x["invited"])
                    n=int(d and x["invited"] and x["response_status"] in states)
                    return n,d
                b=[classify(x) for x in known]
                base_n=sum(x[0] for x in b);base_d=sum(x[1] for x in b)
                values=[];undefined=False;witnesses=set()
                for bits in product((False,True),repeat=len(unknown)):
                    c=[classify(x) for x,take in zip(unknown,bits) if take]
                    n=base_n+sum(x[0] for x in c);d=base_d+sum(x[1] for x in c)
                    if not d:undefined=True;continue
                    values.append(Fraction(n,d))
                    witnesses.add((c.count((1,1)),c.count((0,1)),c.count((0,0)),n,d))
                m=out[key]
                self.assertEqual(m["known_baseline"]["eligible_numerator"],base_n)
                self.assertEqual(m["known_baseline"]["eligible_denominator"],base_d)
                self.assertEqual(m["undefined_assignment_possible"],undefined)
                self.assertEqual(m["valid_assignment_available"],bool(values))
                for endpoint,op in (("minimum",min),("maximum",max)):
                    w=m[endpoint]
                    self.assertEqual(frac(w["fraction"]) if w else None,op(values) if values else None)
                    if w:self.assertIn((w["unknown_eligible_successes"],w["unknown_eligible_failures"],w["unknown_eligible_nondenominator"],w["eligible_numerator"],w["eligible_denominator"]),witnesses)

    def test_paired_negative_validation(self):
        r=record("a","unknown",True,"complete")
        bad=[b'{"records":[],"records":[]}',b'\xff',b'{"records":NaN}',b' '*(1048576+1),
             b'{"records":[],"other":null}',b'{"records":{}}',b'\xef\xbb\xbf{"records":[]}',
             b'{"records":[{"id":"a","id":"b","eligibility":"unknown","invited":true,"response_status":"complete"}]}']
        for k,v in [("eligibility","bad"),("response_status","bad"),("invited",1),("invited",False),
                    ("id",""),("id","\u0085"),("id","\ud800"),("id","π"*65),("extra",None),
                    ("exclusion_reason","bad")]:
            bad.append(raw([{**r,k:v}]))
        bad.extend([raw([r,r]),raw([{"id":"a","eligibility":"unknown","invited":True,"response_status":"excluded"}]),
                    raw([{**record("a","unknown",True,"excluded"),"exclusion_reason":"x\n"}]),
                    raw([record(str(i),"eligible",False,"none") for i in range(5001)])])
        for data in bad:
            for invoke in (js,py):
                cp=invoke(data);self.assertEqual((cp.returncode,cp.stdout),(2,b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
