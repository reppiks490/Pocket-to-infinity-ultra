"""Independent dense exact scenario transitions and exhaustive difference oracle."""
from fractions import Fraction
import copy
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

delta=importlib.import_module("portable_lattice.l09.envelope-delta.envelope_delta")
env=delta._ENVELOPE
STATES=("guaranteed_overload","possible_only_overload","no_overload_possible","unknown")
COVERAGE=("both_known","before_known_after_unknown","before_unknown_after_known","both_unknown")

def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")).hexdigest()
def scenario(window,demands,schedule):
    return {"window":list(window),"intervals":[{"id":str(i),"start":a,"end":b,"weight":w} for i,(a,b,w) in enumerate(demands)],
            "schedule":[{"start":a,"end":b,"min_capacity":lo,"max_capacity":hi} for a,b,lo,hi in schedule]}
def wrap(s,units=None):
    binding={"units":dict(units or {"duration":"caller ticks","demand":"declared demand-units"}),"request":s}
    return {**binding,"binding_sha256":sha(binding),"receipt_sha256":sha(env.audit(s))}
def request(before,after):return {"before":wrap(before),"after":wrap(after)}
def cli(q,raw=False,cwd=None):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l09.envelope-delta.envelope_delta"],
                          input=q if raw else json.dumps(q).encode(),capture_output=True,cwd=cwd)

def value_at(s,t):
    load=sum(x["weight"] for x in s["intervals"] if x["start"]<=t<x["end"])
    found=next(((i,x["min_capacity"],x["max_capacity"]) for i,x in enumerate(s["schedule"]) if x["start"]<=t<x["end"]),None)
    if found is None:return load,None,"unknown"
    i,lo,hi=found
    return load,found,"guaranteed_overload" if load>hi else "possible_only_overload" if load>lo else "no_overload_possible"

def coverage(b,a):
    if b is not None and a is not None:return "both_known"
    if b is not None:return "before_known_after_unknown"
    if a is not None:return "before_unknown_after_known"
    return "both_unknown"

def oracle(b,a):
    pts={t:(value_at(b,t),value_at(a,t)) for t in range(*b["window"])}
    matrix={s:{t:0 for t in STATES} for s in STATES}
    cov={k:0 for k in COVERAGE};dem={k:[0,0] for k in COVERAGE}
    known=[]
    for t,(left,right) in pts.items():
        bl,bc,bs=left;al,ac,as_=right
        matrix[bs][as_]+=1;k=coverage(bc,ac);cov[k]+=1;dem[k][0]+=bl;dem[k][1]+=al
        if k=="both_known":known.append((bl,bc[0],al,ac[0]))
    # Enumerate every tiny per-span integer capacity assignment independently.
    # Sharp extrema over real bounds also attained at these included endpoints.
    def possibilities(s,side):
        ranges=[range(x["min_capacity"],x["max_capacity"]+1) for x in s["schedule"]]
        results=[]
        for values in itertools.product(*ranges):
            ds=us=cs=0
            for bl,bi,al,ai in known:
                demand,capacity=(Fraction(bl),Fraction(values[bi])) if side==0 else (Fraction(al),Fraction(values[ai]))
                ds+=max(0,demand-capacity);us+=max(0,capacity-demand);cs+=capacity
            results.append((ds,us,cs))
        return results
    lhs=possibilities(b,0);rhs=possibilities(a,1)
    deficits=[y[0]-x[0] for x in lhs for y in rhs];unused=[y[1]-x[1] for x in lhs for y in rhs]
    capacities=[y[2]-x[2] for x in lhs for y in rhs]
    return pts,matrix,cov,dem,(min(deficits),max(deficits)),(min(unused),max(unused)),(min(capacities),max(capacities))

class DeltaTests(unittest.TestCase):
    def check(self,q):
        r=delta.audit(q)
        b,a=q["before"]["request"],q["after"]["request"]
        pts,matrix,cov,dem,deficit,unused,capacity=oracle(b,a)
        self.assertEqual(r["transitions_duration"],matrix)
        self.assertEqual(r["coverage_duration"],cov)
        self.assertEqual(sum(c["duration"] for c in r["cells"]),len(pts))
        for k,(bl,al) in dem.items():
            self.assertEqual(r["demand_unit_time_by_coverage"][k],{"before":str(bl),"after":str(al),"delta":str(al-bl)})
        for key,values in [("deficit_delta",deficit),("unused_delta",unused),("capacity_delta",capacity)]:
            self.assertEqual(r["known_known"][key],{"min":str(values[0]),"max":str(values[1])} if cov["both_known"] else None)
        self.assertEqual(r["known_known"]["duration"],cov["both_known"])
        self.assertEqual(r["known_known"]["demand_delta"],str(dem["both_known"][1]-dem["both_known"][0]))
        for t,(left,right) in pts.items():
            cells=[c for c in r["cells"] if c["start"]<=t<c["end"]]
            self.assertEqual(len(cells),1)
            c=cells[0];self.assertEqual((c["before"]["load"],c["before"]["status"]),(left[0],left[2]))
            self.assertEqual((c["after"]["load"],c["after"]["status"]),(right[0],right[2]))
            self.assertEqual(c["coverage"],coverage(left[1],right[1]))
            if c["coverage"]!="both_known":
                self.assertIsNone(c["difference"]["deficit_delta"]);self.assertIsNone(c["difference"]["unused_delta"])
            else:
                bl,(_,bmin,bmax),_=left;al,(_,amin,amax),_=right;duration=c["duration"]
                def bounds(x,y):return {"min":str(x*duration),"max":str(y*duration)}
                self.assertEqual(c["difference"]["capacity_delta"],bounds(amin-bmax,amax-bmin))
                self.assertEqual(c["difference"]["deficit_delta"],bounds(max(0,al-amax)-max(0,bl-bmin),max(0,al-amin)-max(0,bl-bmax)))
                self.assertEqual(c["difference"]["unused_delta"],bounds(max(0,amin-al)-max(0,bmax-bl),max(0,amax-al)-max(0,bmin-bl)))
        self.assertTrue(all(r["conservation"].values()))
        return r

    def test_simultaneous_unknown_and_transition_fixture(self):
        b=scenario((-2,6),[(-3,1,2),(1,4,5),(4,6,0)], [(-2,0,0,1),(0,3,2,4),(4,5,0,0)])
        a=scenario((-2,6),[(-2,0,1),(0,2,4),(2,6,2)], [(-1,2,1,3),(2,5,3,3)])
        r=self.check(request(b,a))
        self.assertGreater(r["coverage_duration"]["both_known"],0)
        self.assertGreater(r["coverage_duration"]["before_known_after_unknown"],0)
        self.assertGreater(r["coverage_duration"]["before_unknown_after_known"],0)
        self.assertGreater(r["coverage_duration"]["both_unknown"],0)
        self.assertGreater(sum(r["transitions_duration"][s][s2] for s in STATES for s2 in STATES if s!=s2),0)

    def test_independent_equal_uncertain_vs_fixed_zero(self):
        b=scenario((0,4),[(0,4,2)],[(0,4,1,3)])
        r=self.check(request(b,b))
        self.assertEqual(r["known_known"]["deficit_delta"],{"min":"-4","max":"4"})
        self.assertEqual(r["known_known"]["unused_delta"],{"min":"-4","max":"4"})
        self.assertEqual(r["known_known"]["demand_delta"],"0")
        self.assertTrue(r["independent_scenario_capacity_assumption"])
        z=scenario((0,4),[(0,4,2)],[(0,4,1,1)])
        r=self.check(request(z,z))
        self.assertEqual(r["known_known"]["deficit_delta"],{"min":"0","max":"0"})

    def test_unknown_zero_and_no_known_known(self):
        for b,a in [(scenario((0,4),[(0,4,3)],[]),scenario((0,4),[(0,4,1)],[])),
                    (scenario((0,4),[],[(0,2,0,0)]),scenario((0,4),[],[(2,4,0,0)])),
                    (scenario((0,0),[],[]),scenario((0,0),[],[]))]:
            r=self.check(request(b,a));self.assertFalse(r["known_known"]["bounds_available"])
            self.assertIsNone(r["known_known"]["deficit_delta"])

    def test_seeded_fraction_exhaustive(self):
        rng=random.Random(9092)
        for _ in range(80):
            n=rng.randrange(0,6)
            def make():
                ds=[]
                for i in range(rng.randrange(5)):
                    s,e=sorted((rng.randrange(-2,8),rng.randrange(-2,8)));ds.append((s,e,rng.randrange(5)))
                sc=[];i=0
                while i<n:
                    end=min(n,i+rng.randrange(1,3));low=rng.randrange(4)
                    if rng.randrange(3):sc.append((i,end,low,low+rng.randrange(3)))
                    i=end
                return scenario((0,n),ds,sc)
            self.check(request(make(),make()))

    def test_huge_signed_exact_and_refinement_cap(self):
        lo,hi=-2147483648,2147483647;w=2147483647
        b=scenario((lo,hi),[(lo,hi,w)]*2000,[(lo,hi,0,0)])
        a=scenario((lo,hi),[],[(lo,hi,0,0)])
        q=request(b,a);r=delta.audit(q)
        expected=-w*2000*(hi-lo)
        self.assertEqual(r["known_known"]["deficit_delta"],{"min":str(expected),"max":str(expected)})
        self.assertEqual(r["known_known"]["demand_delta"],str(expected))
        p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        # Disjoint one-unit schedules offset across 6000-unit window;
        # each A is within its cap but union refinement exceeds ours.
        b=scenario((0,6000),[],[(i,i+1,0,1) for i in range(0,6000,4)])
        a=scenario((0,6000),[],[(i,i+1,0,1) for i in range(2,6000,4)])
        p=cli(request(b,a));self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")

    def test_actual_cli_and_upstream_receipt(self):
        q=request(scenario((0,4),[(0,3,2)],[(0,4,1,3)]),scenario((0,4),[(2,4,3)],[(1,4,1,2)]))
        r=self.check(q);p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        for role in ("before","after"):
            old=subprocess.run([sys.executable,"-B","-m","portable_lattice.l09.capacity-envelope.envelope"],
                               input=json.dumps(q[role]["request"]).encode(),capture_output=True)
            self.assertEqual(old.returncode,0,old.stderr);self.assertEqual(sha(json.loads(old.stdout)),q[role]["receipt_sha256"])
        wire=json.dumps(q).encode();p=cli(wire+b" "*(delta.MAX_INPUT_BYTES-len(wire)),raw=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        with patch.object(delta,"MAX_OUTPUT_BYTES",32):
            with self.assertRaises(delta.Refused):delta.audit(q)

    def test_invalid_tamper_and_unit_refusals(self):
        base=request(scenario((0,4),[],[(0,4,1,2)]),scenario((0,4),[],[(0,4,2,3)]))
        def bind(s):s["binding_sha256"]=sha({k:s[k] for k in ("units","request")})
        def units(q):q["after"]["units"]["demand"]="different";bind(q["after"])
        def duration_units(q):q["after"]["units"]["duration"]="different";bind(q["after"])
        def bounds(q):q["before"]["request"]["schedule"][0]["min_capacity"]=9;bind(q["before"])
        def window(q):q["after"]["request"]["window"]=[0,5];bind(q["after"])
        def overlap(q):q["after"]["request"]["schedule"].append({"start":1,"end":3,"min_capacity":0,"max_capacity":1});bind(q["after"])
        for mutate in (units,duration_units,bounds,window,overlap,lambda q:q["before"].update(receipt_sha256="0"*64),
                       lambda q:q["after"].update(binding_sha256="0"*64),lambda q:q.pop("before"),
                       lambda q:q["after"]["units"].update(duration="bad\u202e unit"),lambda q:q["before"].update(extra=True),
                       lambda q:q["after"].update(request=None)):
            q=copy.deepcopy(base);mutate(q);p=cli(q)
            self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})
        for raw in (b'{"before":null,"before":null}',b'\xff',b'{"x":NaN}',b'{"x":1.0}',b" "*(delta.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_dependency_gate(self):
        q=request(scenario((0,1),[],[]),scenario((0,1),[],[]));base=Path(delta.__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp);own=target/"portable_lattice/l09/envelope-delta";own.mkdir(parents=True)
            (own/"envelope_delta.py").write_bytes(Path(delta.__file__).read_bytes())
            for name,size,pin in delta.SOURCE_PINS:
                p=target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((base/name).read_bytes())
            p=target/"portable_lattice/l09/interval_ledger.py";src=p.read_bytes()
            first,rest=src.split(b"\n",1);marker=b'print("UNREVIEWED_MARKER")'
            changed=marker+b" "*(len(first)-len(marker))+b"\n"+rest;self.assertEqual(len(changed),len(src))
            for data in (changed,src+b'\nprint("UNREVIEWED_MARKER")\n',None):
                if data is None:p.unlink()
                else:p.write_bytes(data)
                out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
                self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
            p.write_bytes(src);out=cli(q,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)
            p=target/"portable_lattice/l09/capacity-envelope/envelope.py";src=p.read_bytes()
            first,rest=src.split(b"\n",1);p.write_bytes(b"#"+b" "*(len(first)-1)+b"\n"+rest)
            out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
            p.unlink();out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
            p.write_bytes(src);out=cli(q,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)

if __name__=="__main__":unittest.main()
