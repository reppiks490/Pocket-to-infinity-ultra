"""Synthetic independent raw-row enumerator; no production helpers in oracle."""
import copy
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest
import coupled_bounds as m

METRICS = {
    "eligible_complete": (False, {"complete"}),
    "invited_eligible_complete": (True, {"complete"}),
    "eligible_nonexcluded_recorded_response": (False, {"complete","partial"}),
    "invited_eligible_nonexcluded_recorded_response": (True, {"complete","partial"}),
}
def row(id,e="unknown",s="complete",i=True):
    return dict(id=id,eligibility=e,invited=i,response_status=s)
def spec(a,b,share=(),roster=None):
    return dict(roster_ids=sorted({r["id"] for r in a+b}) if roster is None else roster,
                waves=[dict(wave_id="before",records=a),dict(wave_id="after",records=b)],
                shared_unknown_ids=list(share))
def frac(v):
    return None if v is None else Fraction(v["numerator"],v["denominator"])
def oracle(q,k):
    inv, statuses=METRICS[k]
    a,b=[w["records"] for w in q["waves"]]
    unknown=[[r["id"] for r in x if r["eligibility"]=="unknown"] for x in (a,b)]
    pairs=[]
    for x in product((False,True),repeat=len(unknown[0])):
        for y in product((False,True),repeat=len(unknown[1])):
            maps=[dict(zip(ids,bits)) for ids,bits in zip(unknown,(x,y))]
            if any(maps[0][s]!=maps[1][s] for s in q["shared_unknown_ids"]):continue
            counts=[]
            for rows,assignment in zip((a,b),maps):
                chosen=[r for r in rows if (r["eligibility"]=="eligible" or (r["eligibility"]=="unknown" and assignment[r["id"]])) and (not inv or r["invited"])]
                counts.append((sum(r["response_status"] in statuses for r in chosen),len(chosen)))
            (n,d),(nn,dd)=counts
            delta=Fraction(nn,dd)-Fraction(n,d) if d and dd else None
            pairs.append((delta,counts,maps))
    return pairs

class Tests(unittest.TestCase):
    def check_oracle(self,q):
        z=m.audit(q)
        self.assertEqual(set(z["metrics"]),set(METRICS))
        for k,v in z["metrics"].items():
            pairs=oracle(q,k)
            vals=[p[0] for p in pairs if p[0] is not None]
            self.assertEqual(z["assignment_count"],len(pairs))
            self.assertEqual(v["defined_assignment_count"],len(vals))
            self.assertEqual(v["undefined_assignment_count"],len(pairs)-len(vals))
            self.assertEqual(v["before_undefined_assignment_count"],sum(not p[1][0][1] for p in pairs))
            self.assertEqual(v["after_undefined_assignment_count"],sum(not p[1][1][1] for p in pairs))
            self.assertEqual(frac(v["minimum_delta"]),min(vals) if vals else None)
            self.assertEqual(frac(v["maximum_delta"]),max(vals) if vals else None)
            for which in ("minimum","maximum"):
                witness=v[which+"_witness"]
                if not vals:self.assertIsNone(witness);continue
                self.assertTrue(any(p[0]==frac(v[which+"_delta"]) and p[2]==witness["unknown_assignments"] and p[1]==[(witness["before"]["numerator"],witness["before"]["denominator"]),(witness["after"]["numerator"],witness["after"]["denominator"])] for p in pairs))
        return z
    def test_shared_falsifies_independent(self):
        a=[row("shared"),row("known","eligible","none")];q=spec(a,copy.deepcopy(a),["shared"])
        z=self.check_oracle(q)
        for v in z["metrics"].values():
            self.assertEqual(frac(v["minimum_delta"]),0)
            self.assertEqual(frac(v["maximum_delta"]),0)
            self.assertEqual(frac(v["independent_envelope"]["minimum_delta"]),Fraction(-1,2))
            self.assertEqual(frac(v["independent_envelope"]["maximum_delta"]),Fraction(1,2))
            self.assertTrue(v["strictly_tighter"])
    def test_uncoupled_same_id(self):
        a=[row("same"),row("known","eligible","none")]
        z=self.check_oracle(spec(a,a))
        self.assertEqual(z["assignment_count"],4)
        self.assertTrue(all(not v["strictly_tighter"] for v in z["metrics"].values()))
    def test_undefined(self):
        z=self.check_oracle(spec([row("x")],[row("x","unknown","none")],["x"]))
        self.assertEqual(z["assignment_count"],2)
        self.assertEqual(z["metrics"]["eligible_complete"]["undefined_assignment_count"],1)
        z=self.check_oracle(spec([],[],roster=["never"]))
        self.assertEqual(z["unreported_roster_counts"],[1,1])
        self.assertIsNone(z["metrics"]["eligible_complete"]["minimum_delta"])
    def test_noninvited_and_partial(self):
        self.check_oracle(spec([row("x","unknown","none",False),row("k","eligible","complete")],
            [row("x","unknown","partial"),row("j","eligible","none")],["x"]))
    def test_seeded(self):
        rng=random.Random(483901)
        for n in range(120):
            tables=[]
            for w in range(2):
                rows=[]
                for i in range(4):
                    if rng.randrange(5)==0:continue
                    inv=bool(rng.randrange(2))
                    rows.append(row(str(i),rng.choice(["unknown","eligible","ineligible"]),rng.choice(["complete","partial","none"]) if inv else "none",inv))
                tables.append(rows)
            overlap=set(r["id"] for r in tables[0] if r["eligibility"]=="unknown")&set(r["id"] for r in tables[1] if r["eligibility"]=="unknown")
            q=spec(*tables,sorted(x for x in overlap if rng.randrange(2)))
            self.check_oracle(q)
    def test_limit_and_permutation(self):
        a=[row(str(i)) for i in range(12)]
        z=m.audit(spec(a,a,[r["id"] for r in a]))
        self.assertEqual(z["assignment_count"],4096)
        self.assertEqual(z["metrics"]["eligible_complete"]["defined_assignment_count"],4095)
        self.assertEqual(z,m.audit(spec(a[::-1],a[::-1],[r["id"] for r in a[::-1]],roster=[r["id"] for r in a[::-1]])))
        with self.assertRaises(ValueError):m.audit(spec(a+[row("extra")],a,[r["id"] for r in a]))
    def test_validation(self):
        base=spec([row("x")],[row("x")],["x"])
        for bad in [
            spec([row("x")],[],["x"]),spec([row("x","eligible")],[row("x")],["x"]),
            spec([row("x")],[row("x")],["x","x"]),spec([row("x"),row("x")],[row("x")]),
            spec([row("x")],[row("x")],roster=[]),spec([row("x",i=False)],[]),
            dict(base,extra=True),dict(base,roster_ids=["x","x"]),dict(base,waves=[base["waves"][0]]),
            dict(base,waves=[base["waves"][0]]*2),dict(base,shared_unknown_ids=None),
            spec([row("x","unknown","excluded")],[]),spec([row("x\ud800")],[]),
        ]:
            with self.subTest(bad=repr(bad)),self.assertRaises(ValueError):m.audit(bad)
    def test_actual_cli(self):
        cli=Path(__file__).with_name("coupled_bounds.py")
        q=spec([row("x")],[row("x")],["x"])
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(q).encode(),capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),m.audit(q))
        raw=json.dumps(q).encode()
        padded=raw+b" "*(1048576-len(raw))
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=padded,capture_output=True)
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),m.audit(q))
        a=[row(str(i)) for i in range(12)]
        limit=spec(a,a,[r["id"] for r in a])
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(limit).encode(),capture_output=True)
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),m.audit(limit))
        for raw in (b'{"roster_ids":[],"roster_ids":[]}',b'{"x":1}',b'\xff',b' '*1048577,b'{"x":NaN}'):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"");self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

if __name__=="__main__":unittest.main()
