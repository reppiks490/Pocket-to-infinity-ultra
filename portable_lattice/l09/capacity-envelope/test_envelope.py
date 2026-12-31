"""Synthetic exact capacity envelopes, independent exhaustive assignments."""
from fractions import Fraction
import hashlib
import importlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from portable_lattice.l09 import interval_ledger as old
env=importlib.import_module("portable_lattice.l09.capacity-envelope.envelope")

def q(window,demands,schedule):
    return {"window":list(window),"intervals":[dict(id=str(i),start=a,end=b,weight=w) for i,(a,b,w) in enumerate(demands)],
            "schedule":[dict(start=a,end=b,min_capacity=lo,max_capacity=hi) for a,b,lo,hi in schedule]}

def cli(req,raw=False,cwd=None):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l09.capacity-envelope.envelope"],
                          input=req if raw else json.dumps(req).encode(),capture_output=True,cwd=cwd)

def h(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")).hexdigest()

def tiny_oracle(req):
    lo,hi=req["window"];dem=req["intervals"];spans=req["schedule"]
    load={t:sum(x["weight"] for x in dem if x["start"]<=t<x["end"]) for t in range(lo,hi)}
    known={t:next((i for i,s in enumerate(spans) if s["start"]<=t<s["end"]),None) for t in load}
    choices=[range(s["min_capacity"],s["max_capacity"]+1) for s in spans]
    rows=[]
    for assignment in itertools.product(*choices):
        values=[(Fraction(load[t]),Fraction(assignment[i])) for t,i in known.items() if i is not None]
        rows.append((sum(d>c for d,c in values),sum(max(0,d-c) for d,c in values),
                     sum(max(0,c-d) for d,c in values),sum(c for d,c in values)))
    if not rows:raise AssertionError("empty assignment enumeration")
    return dict(known_duration=sum(i is not None for i in known.values()),
                unknown_duration=sum(i is None for i in known.values()),
                known_demand=sum(load[t] for t,i in known.items() if i is not None),
                unknown_demand=sum(load[t] for t,i in known.items() if i is None),
                guaranteed_overload_duration=min(r[0] for r in rows),possible_overload_duration=max(r[0] for r in rows),
                deficit=(min(r[1] for r in rows),max(r[1] for r in rows)),
                unused=(min(r[2] for r in rows),max(r[2] for r in rows)),
                capacity=(min(r[3] for r in rows),max(r[3] for r in rows)))

class EnvelopeTests(unittest.TestCase):
    def check(self,req):
        r=env.audit(req)
        ref=old.analyze(req["window"],[{k:x[k] for k in ("id","start","end")} for x in req["intervals"]])
        self.assertEqual(r["root_interval_ledger_sha256"],h(ref))
        self.assertTrue(all(r["conservation"].values()))
        self.assertEqual(r["durations"]["known"]+r["durations"]["unknown"],r["durations"]["window"])
        self.assertEqual(r["durations"]["guaranteed_overload"]+r["durations"]["possible_only_overload"]+r["durations"]["no_overload_possible"],r["durations"]["known"])
        self.assertEqual(r["durations"]["guaranteed_overload"]+r["durations"]["possible_only_overload"],r["durations"]["possible_overload"])
        return r

    def compare_oracle(self,req):
        r=self.check(req);o=tiny_oracle(req);d=r["durations"];u=r["unit_time"]
        self.assertEqual(d["known"],o["known_duration"])
        self.assertEqual(d["unknown"],o["unknown_duration"])
        self.assertEqual(int(u["known_demand"]),o["known_demand"])
        self.assertEqual(int(u["unknown_demand"]),o["unknown_demand"])
        self.assertEqual(d["guaranteed_overload"],o["guaranteed_overload_duration"])
        self.assertEqual(d["possible_overload"],o["possible_overload_duration"])
        for k in ("deficit","unused","capacity"):
            self.assertEqual(u[k],{"min":str(o[k][0]),"max":str(o[k][1])} if d["known"] else None)
        return r

    def test_known_zero_unknown_and_simultaneous_boundaries(self):
        req=q((-2,7),[(-3,1,2),(1,5,5),(0,6,0),(3,7,1),(7,7,9)], [(-2,1,0,1),(1,3,3,6),(4,6,4,4),(6,7,0,0)])
        r=self.compare_oracle(req)
        self.assertEqual(r["durations"]["unknown"],1)
        self.assertGreater(r["durations"]["guaranteed_overload"],0)
        self.assertGreater(r["durations"]["possible_only_overload"],0)
        unknown=[s for s in r["segments"] if s["status"]=="unknown"]
        self.assertEqual([(s["start"],s["end"],s["capacity"],s["deficit_unit_time"]) for s in unknown],[(3,4,None,None)])
        self.assertTrue(any(s["capacity"]=={"min":0,"max":0} for s in r["segments"]))
        self.assertEqual(r["durations"]["idle"],r["durations"]["empty"]+r["durations"]["zero_weight_only"])

    def test_all_unknown_and_zero_window(self):
        for req in (q((0,5),[(0,5,3)],[]),q((0,0),[(0,1,1)],[]),q((0,5),[],[])):
            r=self.compare_oracle(req)
            self.assertFalse(r["known_capacity_bounds_available"])
            self.assertIsNone(r["unit_time"]["capacity"])
            self.assertIsNone(r["unit_time"]["deficit"])
            self.assertIsNone(r["unit_time"]["unused"])
        r=self.compare_oracle(q((0,5),[(0,5,0)],[(0,5,0,0)]))
        self.assertTrue(r["known_capacity_bounds_available"])
        self.assertEqual(r["unit_time"]["deficit"],{"min":"0","max":"0"})
        self.assertEqual(r["durations"]["zero_weight_only"],5)

    def test_seeded_exhaustive_assignment_oracle(self):
        rng=random.Random(909)
        for _ in range(120):
            end=rng.randrange(0,8);dem=[]
            for i in range(rng.randrange(5)):
                a,b=sorted((rng.randrange(-2,10),rng.randrange(-2,10)))
                dem.append((a,b,rng.randrange(5)))
            schedule=[]
            i=0
            while i<end:
                stop=min(end,i+rng.randrange(1,4))
                if rng.randrange(3):
                    a=rng.randrange(4);b=a+rng.randrange(3)
                    schedule.append((i,stop,a,b))
                i=stop
            req=q((0,end),dem,schedule)
            self.compare_oracle(req)

    def test_sharp_endpoint_bounds_not_joint_extrema(self):
        req=q((0,4),[(0,2,2),(2,4,4)],[(0,4,1,5)])
        r=self.compare_oracle(req)
        self.assertEqual(r["unit_time"]["deficit"],{"min":"0","max":"8"})
        self.assertEqual(r["unit_time"]["unused"],{"min":"0","max":"8"})
        self.assertEqual(r["unit_time"]["capacity"],{"min":"4","max":"20"})
        self.assertEqual(r["durations"]["guaranteed_overload"],0)
        self.assertEqual(r["durations"]["possible_overload"],4)
        # Endpoints for deficit and unused are opposing capacity assignments;
        # the report never asserts all combinations of extrema are feasible.
        self.assertTrue(r["conservation"]["min_capacity_balance"])
        self.assertTrue(r["conservation"]["max_capacity_balance"])

    def test_point_bounds_reduce_to_fixed_exact_math(self):
        req=q((-2,4),[(-2,1,2),(0,4,1)], [(-2,0,1,1),(0,4,3,3)])
        r=self.compare_oracle(req)
        self.assertEqual(r["durations"]["guaranteed_overload"],r["durations"]["possible_overload"])
        for name in ("deficit","unused","capacity"):
            self.assertEqual(r["unit_time"][name]["min"],r["unit_time"][name]["max"])
        req["intervals"].reverse();req["schedule"].reverse()
        self.assertEqual(self.check(req),r)

    def test_huge_integer_and_exact_caps(self):
        lo,hi=old.MIN_ENDPOINT,old.MAX_ENDPOINT
        w=old.MAX_ENDPOINT
        req=q((lo,hi),[(lo,hi,w)]*env.MAX_INTERVALS,[(lo,hi,0,w)])
        r=self.check(req);duration=hi-lo;load=w*env.MAX_INTERVALS
        self.assertEqual(r["unit_time"]["known_demand"],str(load*duration))
        self.assertEqual(r["unit_time"]["deficit"],{"min":str((load-w)*duration),"max":str(load*duration)})
        p=cli(req);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        req=q((0,env.MAX_SPANS),[],[(i,i+1,0,1) for i in range(env.MAX_SPANS)])
        r=self.check(req);self.assertEqual(r["durations"]["known"],env.MAX_SPANS)
        raw=json.dumps(req).encode()
        p=cli(raw+b" "*(env.MAX_INPUT_BYTES-len(raw)),raw=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        with patch.object(env,"MAX_OUTPUT_BYTES",32):
            with self.assertRaises(env.Refused):env.audit(q((0,1),[],[]))

    def test_invalid_and_refusal_controls(self):
        bad=[
            q((0,4),[(0,1,-1)],[]),q((0,4),[(1,0,1)],[]),q((4,0),[],[]),
            q((0,4),[],[(0,2,2,1)]),q((0,4),[],[(0,2,-1,1)]),q((0,4),[],[(0,0,0,1)]),
            q((0,4),[],[(-1,2,0,1)]),q((0,4),[],[(0,3,0,1),(2,4,0,1)]),
            q((0,4),[],[(0,4,0,old.MAX_ENDPOINT+1)]),q((0,4),[(0,1,True)],[]),
            q((0,4),[(0,1,1)]*(env.MAX_INTERVALS+1),[]),
            q((0,env.MAX_SPANS+1),[],[(i,i+1,0,1) for i in range(env.MAX_SPANS+1)]),
        ]
        dup=q((0,4),[(0,1,1),(2,3,2)],[]);dup["intervals"][1]["id"]="0";bad.append(dup)
        extra=q((0,4),[],[(0,2,0,1)]);extra["schedule"][0]["unit"]="unknown";bad.append(extra)
        for req in bad:
            p=cli(req);self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})
        for raw in (b'{"window":null,"window":null}',b'\xff',b'{"x":NaN}',b'{"x":1.0}',b" "*(env.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_pin_guard_no_activation(self):
        dep=Path(old.__file__).read_bytes();src=Path(env.__file__).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            own=Path(tmp)/"portable_lattice/l09/capacity-envelope";own.mkdir(parents=True)
            (own/"envelope.py").write_bytes(src);p=own.parent/"interval_ledger.py"
            first,rest=dep.split(b"\n",1);marker=b'print("UNREVIEWED_MARKER")'
            changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(changed),len(dep))
            for content in (changed,dep+b'\nprint("UNREVIEWED_MARKER")\n',None):
                if content is None:p.unlink()
                else:p.write_bytes(content)
                r=cli(q((0,1),[],[]),cwd=tmp)
                self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
                self.assertEqual(json.loads(r.stderr),{"error":"pinned_dependency_mismatch"})
            p.write_bytes(dep)
            r=cli(q((0,1),[],[]),cwd=tmp);self.assertEqual(r.returncode,0,r.stderr)

    def test_actual_cli_and_legacy_root(self):
        req=q((0,4),[(0,3,2),(2,4,1)],[(0,2,1,3),(3,4,0,1)])
        r=self.compare_oracle(req)
        p=cli(req);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        root_req={"window":req["window"],"intervals":[{k:x[k] for k in ("id","start","end")} for x in req["intervals"]]}
        old_cli=subprocess.run([sys.executable,"-B","-m","portable_lattice.l09.interval_ledger"],input=json.dumps(root_req).encode(),capture_output=True)
        self.assertEqual(old_cli.returncode,0,old_cli.stderr)
        self.assertEqual(h(json.loads(old_cli.stdout)),r["root_interval_ledger_sha256"])

if __name__=="__main__":unittest.main()
