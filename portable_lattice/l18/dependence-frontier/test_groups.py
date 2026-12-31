"""Exact declared-group support with independent exhaustive assignment oracle."""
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

g=importlib.import_module("portable_lattice.l18.dependence-frontier.group_frontier")
A=g._FRONTIER

def req(rows):
    claims=[];groups=[]
    for s,grp,lo,hi in rows:
        claims.append({"measurement_id":"m","window_start":"2026-01-01T00:00:00Z","window_end":"2026-01-01T00:00:01Z",
                       "unit":"declared-unit","source_id":s,"revision_id":"rev-"+s,"lower":str(lo),"upper":str(hi)})
        groups.append({"source_id":s,"dependence_group_id":grp})
    return {"group_id":"synthetic comparison","claims":claims,"source_groups":groups}
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def cli(q,raw=False,cwd=None):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l18.dependence-frontier.group_frontier"],
                          input=q if raw else json.dumps(q).encode(),capture_output=True,cwd=cwd)

def oracle(q):
    mapping={s["source_id"]:s["dependence_group_id"] for s in q["source_groups"]}
    intervals={r["source_id"]:(Fraction(r["lower"]),Fraction(r["upper"])) for r in q["claims"]}
    groups=sorted(set(mapping.values()))
    members={grp:[s for s in intervals if mapping[s]==grp] for grp in groups}
    maximum=0;regions=[]
    for k in range(1,len(groups)+1):
        parts=[]
        for subset in itertools.combinations(groups,k):
            for selected in itertools.product(*(members[x] for x in subset)):
                lo=max(intervals[s][0] for s in selected);hi=min(intervals[s][1] for s in selected)
                if lo<=hi:parts.append((lo,hi))
        if not parts:break
        maximum=k;regions=[]
        for lo,hi in sorted(parts):
            if regions and lo<=regions[-1][1]:regions[-1]=(regions[-1][0],max(hi,regions[-1][1]))
            else:regions.append((lo,hi))
    endpoints=sorted({v for pair in intervals.values() for v in pair})
    atoms=[]
    for i,x in enumerate(endpoints):
        atoms.append(("point",x,x,x))
        if i+1<len(endpoints):atoms.append(("open_span",x,endpoints[i+1],(x+endpoints[i+1])/2))
    expected=[]
    for kind,lo,hi,x in atoms:
        active={s for s,(a,b) in intervals.items() if a<=x<=b}
        support={grp:sorted(active.intersection(members[grp])) for grp in groups if active.intersection(members[grp])}
        if len(support)==maximum:expected.append((kind,lo,hi,x,support))
    return maximum,regions,expected

class GroupTests(unittest.TestCase):
    def check(self,q):
        result=g.audit(q)
        original=A.audit({"group_id":q["group_id"],"claims":q["claims"]})
        self.assertEqual(result["source_frontier_sha256"],sha(original))
        self.assertEqual(result["source_max_compatible_sources"],original["maximum_compatible_sources"])
        self.assertTrue(result["source_frontier_parity_verified"])
        maximum,regions,expected=oracle(q)
        self.assertEqual(result["maximum_compatible_declared_groups"],maximum)
        self.assertEqual([(Fraction(r["lower"]),Fraction(r["upper"])) for r in result["maximum_group_regions"]],regions)
        actual=[]
        for region in result["maximum_group_regions"]:
            for atom in region["atoms"]:
                actual.append((atom["kind"],Fraction(atom["lower"]),Fraction(atom["upper"]),Fraction(atom["witness_coordinate"]),
                               {m["dependence_group_id"]:[x["source_id"] for x in m["source_revisions"]] for m in atom["groups"]}))
        self.assertEqual(actual,expected)
        self.assertFalse(result["independence_inferred"])
        self.assertFalse(result["source_truth_verified"])
        return result

    def test_touching_group_region_source_multiplicity_falsifier(self):
        q=req([("a1","A",0,1),("a2","A",1,2),("b","B",0,2)])
        r=self.check(q)
        self.assertEqual(r["source_max_compatible_sources"],3)
        self.assertEqual(r["maximum_compatible_declared_groups"],2)
        self.assertEqual(len(r["maximum_group_regions"]),1)
        region=r["maximum_group_regions"][0]
        self.assertEqual((region["lower"],region["upper"]),("0","2"))
        self.assertEqual([a["kind"] for a in region["atoms"]],["point","open_span","point","open_span","point"])
        self.assertEqual([a["active_source_count"] for a in region["atoms"]],[2,2,3,2,2])
        q=req([("a1","A",0,1),("a2","A",1,2),("a3","A",0,1),("b","B",0,2)])
        r=self.check(q)
        self.assertEqual(r["source_max_compatible_sources"],4)
        self.assertEqual(r["maximum_compatible_declared_groups"],2)

    def test_source_max_region_differs_from_group_max(self):
        q=req([("a1","A",0,0),("a2","A",0,0),("a3","A",0,0),("b","B",2,2),("c","C",2,2)])
        r=self.check(q)
        self.assertEqual(r["source_max_compatible_sources"],3)
        self.assertEqual(r["maximum_compatible_declared_groups"],2)
        self.assertEqual(r["maximum_group_regions"][0]["lower"],"2")
        self.assertEqual(r["source_maximum_regions"][0]["lower"],"0")

    def test_single_group_disjoint_ties_exact_small_large(self):
        for q in (req([("a","A",0,0),("b","A",2,2)]),
                  req([("a","A",0,2),("b","A",0,2)]),
                  req([("a","A","-99999999999999999999999999999999.99999999999999999999999999999999","0.00000000000000000000000000000001"),
                       ("b","B","0","0.00000000000000000000000000000001")]),
                  req([("a","A",0,0),("b","B",1,1),("c","C",2,2)])):
            r=self.check(q)
            if r["maximum_compatible_declared_groups"]==1:self.assertFalse(r["multi_group_compatibility_available"])

    def test_seeded_exhaustive_group_cartesian_oracle(self):
        rng=random.Random(1803)
        for i in range(120):
            rows=[]
            for n in range(rng.randrange(2,9)):
                lo,hi=sorted((rng.randrange(-5,7),rng.randrange(-5,7)))
                rows.append((str(n),rng.choice(["A","B","C","D"]),lo,hi))
            q=req(rows);original=self.check(q)
            rng.shuffle(q["claims"]);rng.shuffle(q["source_groups"])
            self.assertEqual(self.check(q),original)

    def test_all_unique_groups_matches_source_max(self):
        r=self.check(req([("a","A",0,2),("b","B",1,3),("c","C",2,4)]))
        self.assertEqual(r["maximum_compatible_declared_groups"],r["source_max_compatible_sources"])
        self.assertEqual(r["declared_group_count"],r["source_count"])

    def test_invalid_mapping_context_and_transport(self):
        base=req([("a","A",0,2),("b","B",1,3)])
        mutations=[
          lambda q:q["source_groups"].pop(),
          lambda q:q["source_groups"].append(copy.deepcopy(q["source_groups"][0])),
          lambda q:q["source_groups"].append({"source_id":"other","dependence_group_id":"Z"}),
          lambda q:q["source_groups"][0].update(dependence_group_id=""),
          lambda q:q["source_groups"][0].update(dependence_group_id=1),
          lambda q:q["source_groups"][0].update(extra=True),
          lambda q:q["claims"][0].update(source_id="b"),
          lambda q:q["claims"][0].update(unit="different"),
          lambda q:q["claims"][0].update(window_end="2026-01-01T00:00:02Z"),
          lambda q:q["claims"][0].update(lower="9"),
          lambda q:q["claims"][0].update(lower="1e0"),
          lambda q:q.update(extra=True),
          lambda q:q.update(source_groups=None),
        ]
        for mutate in mutations:
            q=copy.deepcopy(base);mutate(q);p=cli(q)
            self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})
        for raw in (b'{"group_id":"a","group_id":"b"}',b'\xff',b'{"x":NaN}',b'{"x":1.0}',b" "*(g.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_exact_caps_and_actual_cli(self):
        q=req([(str(i),str(i%8),i,i+64) for i in range(g.MAX_SOURCES)])
        r=g.audit(q)
        self.assertEqual(r["source_count"],g.MAX_SOURCES)
        self.assertEqual(r["declared_group_count"],8)
        self.assertEqual(r["atom_count"],g.MAX_ATOMS)
        p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        q=req([(str(i),"A",0,1) for i in range(g.MAX_SOURCES+1)])
        p=cli(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        q=req([("a","A",0,1),("b","B",1,2)])
        r=self.check(q);wire=json.dumps(q).encode()
        p=cli(wire+b" "*(g.MAX_INPUT_BYTES-len(wire)),raw=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        for key in ("MAX_WITNESS_MEMBERS","MAX_OUTPUT_BYTES"):
            with patch.object(g,key,1):
                with self.assertRaises(g.Refused):g.audit(q)

    def test_actual_A_cli_and_dependency_gate(self):
        q=req([("a","A",0,1),("b","B",1,2),("c","A",1,1)])
        r=self.check(q);p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        old=subprocess.run([sys.executable,"-I","-B","portable_lattice/l18/frontier/frontier.py"],
                           input=json.dumps({"group_id":q["group_id"],"claims":q["claims"]}).encode(),capture_output=True)
        self.assertEqual(old.returncode,0,old.stderr);self.assertEqual(sha(json.loads(old.stdout)),r["source_frontier_sha256"])
        base=Path(g.__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/"portable_lattice/l18"
            own=target/"dependence-frontier";own.mkdir(parents=True)
            (own/"group_frontier.py").write_bytes(Path(g.__file__).read_bytes())
            for name,size,pin in g.SOURCE_PINS:
                p=target/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((base/name).read_bytes())
            for name,size,pin in g.SOURCE_PINS:
                p=target/name;src=p.read_bytes()
                first,rest=src.split(b"\n",1);marker=b'print("UNREVIEWED_MARKER")'
                self.assertGreaterEqual(len(first),len(marker))
                p.write_bytes(marker+b" "*(len(first)-len(marker))+b"\n"+rest)
                out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
                self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
                p.write_bytes(src)
            p=target/g.SOURCE_PINS[-1][0];src=p.read_bytes();p.unlink()
            out=cli(q,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
            p.write_bytes(src);out=cli(q,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)

if __name__=="__main__":unittest.main()
