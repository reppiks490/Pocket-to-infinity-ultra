"""CLI and independent interval model tests, synthetic only."""
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path
import interval_ledger as subject

HERE = Path(__file__).resolve().parent

def row(i,a,b):
    return {"id": i, "start": a, "end": b}

def cli(raw):
    return subprocess.run([sys.executable,"-I","-B",str(HERE/"interval_ledger.py")],
                          input=raw, capture_output=True, check=False)

class LedgerTest(unittest.TestCase):
    def test_sample_and_exact_cli(self):
        raw=(HERE/"example.json").read_bytes()
        a=cli(raw)
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertEqual(a.stdout,cli(raw).stdout)
        r=json.loads(a.stdout)
        self.assertEqual(r,subject.analyze(**json.loads(raw)))
        self.assertEqual(r["durations"],{"window":12,"gap":2,"union":10,"double_covered":3,
                                         "multiplicity":13,"excess_multiplicity":3})
        self.assertEqual(r["counts"],{"input":6,"fully_inside":2,"clipped":2,"outside":1,"zero_length":1})
        self.assertEqual(r["peak_concurrency"],2)
        self.assertEqual(next(s for s in r["segments"] if s["start"]==6)["kind"],"gap")
        self.assertTrue(r["conservation"]["window_partition"])
        self.assertTrue(r["conservation"]["interval_partition"])
        self.assertTrue(r["conservation"]["multiplicity"])

    def test_touch_empty_and_bounds(self):
        r=subject.analyze([0,4],[row("a",0,2),row("b",2,4),row("zero",4,4),row("outside",4,5)])
        self.assertEqual(r["peak_concurrency"],1)
        self.assertEqual(r["durations"]["double_covered"],0)
        self.assertEqual(r["counts"]["outside"],1)
        self.assertEqual(r["counts"]["zero_length"],1)
        r=subject.analyze([2,2],[row("a",0,4),row("b",2,2)])
        self.assertEqual(r["segments"],[])
        self.assertEqual(r["counts"]["outside"],1)
        self.assertEqual(r["durations"]["window"],0)
        self.assertEqual(r["peak_concurrency"],0)
        r=subject.analyze([subject.MIN_ENDPOINT,subject.MAX_ENDPOINT],
                          [row("bound",subject.MIN_ENDPOINT,subject.MAX_ENDPOINT)])
        self.assertEqual(r["durations"]["union"],subject.MAX_ENDPOINT-subject.MIN_ENDPOINT)

    def test_high_concurrency_witness_limit(self):
        rows=[row(str(i),0,1) for i in range(20)]
        r=subject.analyze([0,1],rows)
        s=r["segments"][0]
        self.assertEqual(s["count"],20)
        self.assertEqual(s["active_ids"], sorted(x["id"] for x in rows)[:subject.MAX_WITNESS_IDS])
        self.assertEqual(s["omitted_active_ids"],20-subject.MAX_WITNESS_IDS)
        self.assertEqual(r["durations"]["multiplicity"],20)
        self.assertEqual(r["durations"]["double_covered"],1)
        self.assertEqual(r["durations"]["excess_multiplicity"],19)

    def test_rejects_invalid_inputs(self):
        values=[{"window":[1,0],"intervals":[]},
            {"window":[0,2],"intervals":[row("x",2,1)]},
            {"window":[0,2],"intervals":[row("x",0,1),row("x",1,2)]},
            {"window":[0,2],"intervals":[row("",0,1)]},
            {"window":[0,2],"intervals":[row(" ",0,1)]},
            {"window":[0,2],"intervals":[row("x",True,1)]},
            {"window":[0,2],"intervals":[row("x",0,1.0)]},
            {"window":[0,subject.MAX_ENDPOINT+1],"intervals":[]},
            {"window":[0,2],"intervals":[row("é"*65,0,1)]},
            {"window":[0,2],"intervals":[row("x",0,1)|{"extra":1}]},
            {"window":[0,2],"intervals":{}},
            {"window":[0,2],"intervals":[row(str(i),0,1) for i in range(subject.MAX_INTERVALS+1)]},
        ]
        raws=[json.dumps(x).encode() for x in values]+[b'{"window":[0,2],"window":[1,3],"intervals":[]}',
            b'{"window":[0,1],"intervals":[{"id":"a","id":"b","start":0,"end":1}]}',
            b'{"window":[0,NaN],"intervals":[]}',b'\xff',b' '*(subject.MAX_BYTES+1)]
        for raw in raws:
            with self.subTest(raw=raw[:80]):
                cp=cli(raw)
                self.assertEqual((cp.returncode,cp.stdout),(2,b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"],"INVALID_INPUT")

    def test_randomized_integer_oracle(self):
        rng=random.Random(393)
        for _ in range(250):
            lo=rng.randrange(-7,7)
            hi=rng.randrange(lo,8)
            rows=[row(str(i),a,b) for i in range(rng.randrange(16))
                  for a in [rng.randrange(-10,10)] for b in [rng.randrange(a,11)]]
            counts=[sum(x["start"]<=t<x["end"] for x in rows) for t in range(lo,hi)]
            r=subject.analyze([lo,hi],rows)
            d=r["durations"]
            self.assertEqual(d["union"],sum(n>0 for n in counts))
            self.assertEqual(d["gap"],sum(n==0 for n in counts))
            self.assertEqual(d["double_covered"],sum(n>=2 for n in counts))
            self.assertEqual(d["multiplicity"],sum(counts))
            self.assertEqual(r["peak_concurrency"],max(counts,default=0))
            segments=r["segments"]
            actual=[]
            for s in segments:
                self.assertEqual(s["active_ids"], sorted(x["id"] for x in rows
                    if x["start"]<=s["start"]<x["end"])[:subject.MAX_WITNESS_IDS])
                actual += [s["count"]]*(s["end"]-s["start"])
            self.assertEqual(actual,counts)
            self.assertEqual(r,subject.analyze([lo,hi],list(reversed(rows))))
            self.assertTrue(all(r["conservation"].values()))

if __name__=="__main__":
    unittest.main()
