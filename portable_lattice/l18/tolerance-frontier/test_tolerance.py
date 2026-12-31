from fractions import Fraction
from itertools import combinations
import json,random,subprocess,sys,tempfile,shutil,py_compile
from pathlib import Path
import unittest
import tolerance_frontier as m

def row(s,lo,hi):return dict(measurement_id="m",window_start="2026-01-01T00:00:00Z",window_end="2026-01-02T00:00:00Z",unit="u",source_id=s,revision_id="r",lower=str(lo),upper=str(hi))
def req(rows):return dict(group_id="synthetic",claims=rows)
def oracle(rows,k):
    # Independent exact exhaustive subset gap and intersection union, no sweep.
    ints=[(r["source_id"],Fraction(r["lower"]),Fraction(r["upper"])) for r in rows]
    subsets=list(combinations(ints,k))
    gap=lambda s:max(Fraction(0),(max(x[1] for x in s)-min(x[2] for x in s))/2)
    best=min(gap(s) for s in subsets)
    pieces=sorted((max(x[1] for x in s)-best,min(x[2] for x in s)+best) for s in subsets if gap(s)<=best)
    out=[]
    for lo,hi in pieces:
        if out and lo<=out[-1][1]:out[-1]=(out[-1][0],max(hi,out[-1][1]))
        else:out.append((lo,hi))
    return best,out
class Tests(unittest.TestCase):
    def check(self,rows):
        z=m.audit(req(rows));self.assertTrue(z["zero_expansion_reviewed_a_match"])
        self.assertEqual(len(z["support_levels"]),len(rows))
        for r in z["support_levels"]:
            k=r["support_k"];best,regions=oracle(rows,k)
            self.assertEqual(Fraction(r["minimum_symmetric_expansion"]),best)
            self.assertEqual([(Fraction(x["lower"]),Fraction(x["upper"])) for x in r["regions"]],regions)
            for region in r["regions"]:
                p=Fraction(region["witness_coordinate"]);self.assertEqual(p,Fraction(region["lower"]))
                names=sorted(x["source_id"] for x in rows if Fraction(x["lower"])-best<=p<=Fraction(x["upper"])+best)
                self.assertEqual(names,region["witness_source_ids"]);self.assertGreaterEqual(len(names),k)
        self.assertFalse(z["actual_expansion_performed"])
        return z
    def test_ties_disjoint(self):
        z=self.check([row("a",0,0),row("b",2,2),row("c",4,4)])
        self.assertEqual([x["minimum_symmetric_expansion"] for x in z["support_levels"]],["0","1","2"])
        self.assertEqual([x["lower"] for x in z["support_levels"][1]["regions"]],["1","3"])
        self.assertEqual([x["upper"] for x in z["support_levels"][1]["regions"]],["1","3"])
    def test_closed_touching_and_cover(self):
        z=self.check([row("a",0,1),row("b",1,2),row("c",2,3)])
        self.assertEqual([x["minimum_symmetric_expansion"] for x in z["support_levels"]],["0","0","1/2"])
        self.assertEqual(z["support_levels"][0]["regions"][0]["lower"],"0")
        self.assertEqual(z["support_levels"][0]["regions"][0]["upper"],"3")
        self.check([row("a",-2,4),row("b",0,3),row("c",2,2),row("d",2,2)])
    def test_exact_large_and_tiny(self):
        self.check([row("a","-99999999999999999999999999999999.99999999999999999999999999999999","-99999999999999999999999999999999.99999999999999999999999999999999"),
                    row("b","99999999999999999999999999999999.99999999999999999999999999999999","99999999999999999999999999999999.99999999999999999999999999999999")])
        z=self.check([row("a","-0.0","0"),row("b","0.00000000000000000000000000000001","0.00000000000000000000000000000001")])
        self.assertEqual(Fraction(z["support_levels"][1]["minimum_symmetric_expansion"]),Fraction(1,2*10**32))
    def test_generated(self):
        rng=random.Random(92812)
        for _ in range(120):
            rows=[]
            for i in range(rng.randrange(2,9)):
                a=rng.randrange(-10,11);b=a+rng.randrange(0,6)
                rows.append(row(str(i),str(a/2),str(b/2)))
            z=self.check(rows);self.assertEqual(z,m.audit(req(rows[::-1])))
    def test_refusal(self):
        a,b=row("a",0,1),row("b",1,2)
        for rows in ([],[a],[a,a],[a,dict(a,revision_id="r2")],[a,dict(b,unit="other")],[a,dict(b,window_end="2026-01-03T00:00:00Z")],[a,dict(b,lower="3")],[a,dict(b,lower="1e0")],[a,dict(b,lower=1)],[a,dict(b,source_id="")]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):m.audit(req(rows))
        with self.assertRaises(ValueError):m.audit(dict(req([a,b]),extra=True))
    def test_boundary_cli(self):
        rows=[row(str(i),i*3,i*3) for i in range(32)]
        q=req(rows);z=m.audit(q);self.assertEqual(len(z["support_levels"]),32)
        self.assertEqual(z["support_levels"][-1]["minimum_symmetric_expansion"],"93/2")
        self.assertLessEqual(z["work"]["candidate_threshold_count"],1025)
        self.assertLessEqual(z["work"]["endpoint_positions_processed"],65600)
        with self.assertRaises(ValueError):m.audit(req(rows+[row("extra",0,0)]))
        cli=Path(__file__).with_name("tolerance_frontier.py");raw=json.dumps(q).encode()
        for payload in (raw,raw+b" "*(2097152-len(raw))):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=payload,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),z)
        for payload in (b'{"group_id":"x","group_id":"y"}',b'\xff',b' '*2097153,b'{"lower":1}'):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=payload,capture_output=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_distinct_gap_work_and_date_validation(self):
        rows=[row(str(i),2**i,2**i) for i in range(32)]
        q=req(rows);z=m.audit(q)
        self.assertEqual(z["work"]["candidate_threshold_count"],497)
        self.assertEqual(z["support_levels"][-1]["minimum_symmetric_expansion"],"2147483647/2")
        self.assertLessEqual(z["work"]["endpoint_positions_processed"],65600)
        valid=[dict(row("a",0,1),window_start="2024-02-29T00:00:00Z",window_end="2024-03-01T00:00:00Z"),dict(row("b",1,2),window_start="2024-02-29T00:00:00Z",window_end="2024-03-01T00:00:00Z")]
        self.check(valid)
        with self.assertRaises(ValueError):m.audit(req([dict(r,window_start="2025-02-29T00:00:00Z",window_end="2025-03-01T00:00:00Z") for r in valid]))
    def test_dependency_gate(self):
        here=Path(__file__).resolve().parent;root=here.parents[2]
        paths=["portable_lattice/l18/reconcile.py","portable_lattice/l18/intervals/bounds_audit.py","portable_lattice/l18/frontier/frontier.py","portable_lattice/l18/tolerance-frontier/tolerance_frontier.py"]
        raw=json.dumps(req([row("a",0,1),row("b",1,2)])).encode()
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)
            for rel in paths:
                p=dst/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,p)
            cli=dst/paths[-1]
            good=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(good.returncode,0,good.stderr)
            for rel in paths[:-1]:
                dep=dst/rel;original=dep.read_bytes()
                dep.write_bytes(original+b'\nprint("BENIGN_PYC")\n');py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH);dep.write_bytes(original)
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,good.stdout);self.assertEqual(p.returncode,0)
                dep.write_bytes(original+b'\nprint("BENIGN_TAMPER")\n')
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stderr)["error"]["code"],"DEPENDENCY_MISMATCH")
                dep.unlink()
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2)
                dep.write_bytes(original)
if __name__=="__main__":unittest.main()
