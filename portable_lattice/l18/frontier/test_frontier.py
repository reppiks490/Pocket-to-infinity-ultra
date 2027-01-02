from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest
import frontier as m

def row(s,lo,hi,**changes):
    return dict(measurement_id="m",window_start="2026-01-01T00:00:00Z",window_end="2026-01-02T00:00:00Z",unit="u",source_id=s,revision_id="r",lower=str(lo),upper=str(hi),**changes)
def req(rows):return {"group_id":"explicit-cohort","claims":rows}
def oracle(rows):
    """Exhaust all independent source subsets; no sweep/endpoint logic."""
    best=0;regions=set()
    for n in range(1,len(rows)+1):
        for group in combinations(rows,n):
            lo=max(Fraction(r["lower"]) for r in group);hi=min(Fraction(r["upper"]) for r in group)
            if lo<=hi:
                if n>best:best=n;regions.clear()
                regions.add((lo,hi,tuple(sorted(r["source_id"] for r in group))))
    return best,regions
class Tests(unittest.TestCase):
    def check(self,rows):
        z=m.audit(req(rows));n=len(rows)
        k,regions=oracle(rows)
        self.assertEqual(z["maximum_compatible_sources"],k)
        self.assertEqual(z["minimum_exclusion_cardinality"],n-k)
        self.assertEqual({(Fraction(r["lower"]),Fraction(r["upper"]),tuple(r["source_ids"])) for r in z["maximum_regions"]},regions)
        self.assertEqual(z["tied_maximum_region_count"],len(regions))
        for r in z["source_sensitivity"]:
            s=r["source_id"];kk,_=oracle([x for x in rows if x["source_id"]!=s])
            self.assertEqual(r["hypothetical_maximum_without_source"],kk)
            self.assertEqual(r["hypothetical_minimum_exclusions_without_source"],n-1-kk)
            self.assertEqual(r["maximum_support_decrease"],k-kk)
            self.assertEqual(r["maximum_region_membership_count"],sum(s in x[2] for x in regions))
        return z
    def test_tied_touching(self):
        rows=[row("a","0","1"),row("b","1","2"),row("c","2","3")]
        z=self.check(rows)
        self.assertEqual(z["tied_maximum_region_count"],2)
        self.assertEqual(z["maximum_compatible_sources"],2)
        self.assertEqual([r["lower"] for r in z["maximum_regions"]],["1","2"])
        self.assertEqual([r["upper"] for r in z["maximum_regions"]],["1","2"])
        self.assertEqual(z,self.check(rows[::-1]))
    def test_all_disjoint_and_all_compatible(self):
        z=self.check([row("a",-5,-3),row("b",-2,-1),row("c",0,0)])
        self.assertEqual(z["maximum_compatible_sources"],1)
        self.assertFalse(z["multi_source_compatibility_available"])
        z=self.check([row("a",0,9),row("b",1,8),row("c",2,7)])
        self.assertEqual(z["minimum_exclusion_cardinality"],0)
        self.assertEqual(z["maximum_regions"][0]["source_ids"],["a","b","c"])
    def test_exact_decimal_and_zero(self):
        self.check([row("a","-0.00000000000000000000000000000001","0.00000000000000000000000000000001"),
                    row("b","-0.0","0"),row("c","0.00000000000000000000000000000001","99999999999999999999999999999999")])
        self.check([row("a","99999999999999999999999999999998.99999999999999999999999999999999","99999999999999999999999999999999"),
                    row("b","99999999999999999999999999999999","99999999999999999999999999999999")])
    def test_generated_subset_oracle(self):
        rng=random.Random(328144)
        for i in range(150):
            rows=[]
            for n in range(rng.randrange(2,11)):
                lo=rng.randrange(-10,11);hi=lo+rng.randrange(0,8)
                rows.append(row(str(n),str(Fraction(lo,2).numerator/ Fraction(lo,2).denominator),str(Fraction(hi,2).numerator/Fraction(hi,2).denominator)))
            self.check(rows)
    def test_validate_refuse(self):
        a,b=row("a",0,1),row("b",1,2)
        bad=[
            [],[a],[a,a],[a,dict(a,revision_id="r2")],[a,dict(a,lower="-2")],
            [a,dict(b,unit="other")],[a,dict(b,measurement_id="different")],
            [a,dict(b,window_end="2026-01-03T00:00:00Z")],[a,dict(b,window_start="2026-01-02T00:00:00Z")],
            [a,dict(b,lower="3")],[a,dict(b,lower=1)],[a,dict(b,lower="1e0")],
            [a,dict(b,source_id="")],[a,dict(b,source_id="x"*129)],[a,dict(b,revision_id="")],
            [a,dict(b,extra="field")]
        ]
        for rows in bad:
            with self.subTest(rows=rows),self.assertRaises(ValueError):m.audit(req(rows))
        with self.assertRaises(ValueError):m.audit({"group_id":"x","claims":[a,b],"extra":"x"})
    def test_max_source_boundary(self):
        rows=[row(str(i),0,1) for i in range(128)]
        z=m.audit(req(rows));self.assertEqual(z["maximum_compatible_sources"],128)
        self.assertEqual(z["minimum_exclusion_cardinality"],0)
        self.assertEqual(len(z["source_sensitivity"]),128)
        with self.assertRaises(ValueError):m.audit(req(rows+[row("extra",0,1)]))
    def test_real_cli(self):
        cli=Path(__file__).with_name("frontier.py")
        raw=json.dumps(req([row("a",0,1),row("b",1,2)])).encode()
        for q in (raw,raw+b" "*(2097152-len(raw))):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=q,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),m.audit(json.loads(raw)))
        for raw in (b'{"group_id":"x","group_id":"y","claims":[]}',b'{"group_id":1,"claims":[]}',b'\xff',b' '*2097153):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_nested_identical_point(self):
        self.check([row("a",0,10),row("b",4,4),row("c",4,4),row("d",5,8)])
if __name__=="__main__":unittest.main()
