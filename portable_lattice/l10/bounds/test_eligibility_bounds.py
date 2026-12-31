"""Actual CLI and independent assignment enumeration for unknown eligibility."""
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from portable_lattice.l10.bounds import eligibility_bounds as subject

FILE=Path(__file__).with_name("example.json")
def r(id,e,inv,s,**kw):return dict(id=id,eligibility=e,invited=inv,response_status=s,**kw)
def ratio(a,b):return {"numerator":a,"denominator":b}
def cli(value):
    raw=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run([sys.executable,"-m","portable_lattice.l10.bounds.eligibility_bounds"],
                          input=raw,capture_output=True,check=False)
def frac(x):return None if x is None else Fraction(x["numerator"],x["denominator"])
METRICS={
    "eligible_complete":(False,{"complete"}),
    "invited_eligible_complete":(True,{"complete"}),
    "eligible_nonexcluded_recorded_response":(False,{"complete","partial"}),
    "invited_eligible_nonexcluded_recorded_response":(True,{"complete","partial"}),
}
def contribution(row,invited_only,statuses):
    d=not invited_only or row["invited"]
    n=d and row["invited"] and row["response_status"] in statuses
    return int(n),int(d)

class BoundsTests(unittest.TestCase):
    def test_actual_cli_sample(self):
        raw=FILE.read_bytes();p=cli(raw)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,cli(raw).stdout)
        out=json.loads(p.stdout)
        metrics=out["metrics"]
        allc=metrics["eligible_complete"]
        self.assertEqual(allc["known_baseline"]["fraction"],ratio(1,2))
        self.assertEqual(allc["minimum"]["fraction"],ratio(1,5))
        self.assertEqual(allc["maximum"]["fraction"],ratio(2,3))
        invited=metrics["invited_eligible_complete"]
        self.assertEqual(invited["minimum"]["fraction"],ratio(1,3))
        self.assertEqual(invited["maximum"]["fraction"],ratio(1,1))
        self.assertEqual(metrics["eligible_nonexcluded_recorded_response"]["minimum"]["fraction"],ratio(1,4))
        self.assertEqual(metrics["eligible_nonexcluded_recorded_response"]["maximum"]["fraction"],ratio(3,4))
        self.assertFalse(out["probability_estimated"])
        self.assertFalse(out["source_completeness_verified"])
        self.assertNotIn(b"unknown-complete",p.stdout)

    def test_zero_denominator(self):
        cases=[
            ([],None,None,True),
            ([r("u","unknown",False,"none")],None,None,True),
            ([r("u","unknown",True,"complete")],Fraction(1),Fraction(1),True),
            ([r("u","unknown",True,"excluded",exclusion_reason="x")],Fraction(0),Fraction(0),True),
            ([r("a","unknown",True,"complete"),r("b","unknown",True,"none")],Fraction(0),Fraction(1),True),
            ([r("k","eligible",True,"none")],Fraction(0),Fraction(0),False),
        ]
        for rows,lo,hi,undefined in cases:
            x=subject.bounds(rows)["metrics"]["invited_eligible_complete"]
            self.assertEqual(x["undefined_assignment_possible"],undefined)
            self.assertEqual(x["valid_assignment_available"],lo is not None)
            self.assertEqual(frac(x["minimum"]["fraction"]) if x["minimum"] else None,lo)
            self.assertEqual(frac(x["maximum"]["fraction"]) if x["maximum"] else None,hi)

    def test_independent_enumeration(self):
        rng=random.Random(10)
        for i in range(250):
            rows=[]
            for j in range(rng.randrange(10)):
                e=rng.choice(["eligible","ineligible","unknown"])
                inv=rng.choice([True,False])
                s=rng.choice(["none","partial","complete","excluded"]) if inv else "none"
                rows.append(r(str(j),e,inv,s,**({"exclusion_reason":"x"} if s=="excluded" else {})))
            out=subject.bounds(rows)["metrics"]
            known=[x for x in rows if x["eligibility"]=="eligible"]
            unknown=[x for x in rows if x["eligibility"]=="unknown"]
            for name,(inv,status) in METRICS.items():
                base=[contribution(row,inv,status) for row in known]
                n=sum(x[0] for x in base);d=sum(x[1] for x in base)
                values=[];undefined=False
                count_witnesses=set()
                for bits in product((False,True),repeat=len(unknown)):
                    picked=[contribution(row,inv,status) for row,take in zip(unknown,bits) if take]
                    nn=n+sum(x[0] for x in picked);dd=d+sum(x[1] for x in picked)
                    if dd:
                        v=Fraction(nn,dd);values.append(v)
                        count_witnesses.add((sum(x==(1,1) for x in picked),sum(x==(0,1) for x in picked),
                                             sum(x==(0,0) for x in picked),nn,dd))
                    else:undefined=True
                got=out[name]
                self.assertEqual(got["undefined_assignment_possible"],undefined)
                self.assertEqual(got["known_baseline"]["eligible_numerator"],n)
                self.assertEqual(got["known_baseline"]["eligible_denominator"],d)
                self.assertEqual(got["valid_assignment_available"],bool(values))
                for endpoint,want in (("minimum",min(values) if values else None),("maximum",max(values) if values else None)):
                    witness=got[endpoint]
                    self.assertEqual(frac(witness["fraction"]) if witness else None,want)
                    if witness:
                        self.assertIn((witness["unknown_eligible_successes"],witness["unknown_eligible_failures"],
                                       witness["unknown_eligible_nondenominator"],witness["eligible_numerator"],
                                       witness["eligible_denominator"]),count_witnesses)

    def test_fixed_noneligible_responses_exclusion_and_order(self):
        records=json.loads(FILE.read_bytes())["records"]
        a=subject.bounds(records);b=subject.bounds(list(reversed(records)))
        self.assertEqual(a,b)
        reduced=[x for x in records if x["eligibility"]!="ineligible"]
        self.assertEqual(a["metrics"],subject.bounds(reduced)["metrics"])

    def test_invalid_cli_and_input_caps(self):
        raw=[b'{"records":[],"records":[]}',b'\xff',b'{"records":NaN}',b' '*(subject.MAX_BYTES+1),
             b'{"records":[],"unexpected":0}',b'{"records":{}}']
        rec=r("x","unknown",True,"complete")
        for k,v in [("eligibility","bad"),("response_status","bad"),("invited",1),
                    ("invited",False),("id",""),("id","x"*129),("extra","unexpected")]:
            raw.append(json.dumps({"records":[{**rec,k:v}]}).encode())
        raw.append(json.dumps({"records":[rec,rec]}).encode())
        raw.append(json.dumps({"records":[r("x","unknown",True,"excluded")]}).encode())
        raw.append(json.dumps({"records":[r("x","unknown",True,"complete",exclusion_reason="bad")]}).encode())
        raw.append(json.dumps({"records":[r(str(i),"eligible",False,"none") for i in range(5001)]}).encode())
        for request in raw:
            p=cli(request)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
            self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":
    unittest.main()
