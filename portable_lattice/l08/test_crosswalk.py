import unittest, json, subprocess, sys
from pathlib import Path
from crosswalk import audit, MAX_CATEGORIES, MAX_EDGES, MAX_INPUT_BYTES

def spec(source, target, edges, *, version="v2", cardinality="many_to_one"):
    return {"source_vocab":source, "target_vocab":target, "selected_version":version,
            "cardinality":cardinality,
            "edges":[{"source":s,"target":t,"version":v} for s,t,v in edges]}

class AuditTests(unittest.TestCase):
    def test_many_to_one_valid(self):
        r=audit(spec(["a","b"],["x"],[("a","x","v2"),("b","x","v2")]))
        self.assertTrue(r["valid"])
        self.assertEqual(r["selected"]["unmapped_sources"],[])
        self.assertEqual(r["selected"]["cardinality_violations"],[])
    def test_one_to_one_collision(self):
        r=audit(spec(["a","b"],["x"],[("a","x","v2"),("b","x","v2")],cardinality="one_to_one"))
        self.assertFalse(r["valid"])
        self.assertEqual(r["selected"]["cardinality_violations"],[{"target":"x","sources":["a","b"]}])
    def test_conflicts_duplicate_edge_and_missing(self):
        r=audit(spec(["a","b","c"],["x","y","z"],[("a","x","v2"),("a","x","v2"),("a","y","v2"),("b","y","v2")]))
        self.assertEqual(r["selected"]["duplicate_edges"],[{"source":"a","target":"x","count":2}])
        self.assertEqual(r["selected"]["conflicting_sources"],[{"source":"a","targets":["x","y"]}])
        self.assertEqual(r["selected"]["unmapped_sources"],["c"])
        self.assertEqual(r["selected"]["uncovered_targets"],["z"])
        self.assertFalse(r["valid"])
    def test_old_versions_are_separate(self):
        r=audit(spec(["a","b"],["x","y"],[("a","x","v1"),("a","x","v1"),("b","y","v1"),("a","y","v2"),("b","x","v2")]))
        self.assertTrue(r["valid"])
        self.assertEqual(r["selected"]["duplicate_edges"],[])
        self.assertEqual(r["version_differences"],[{"version":"v1","source":"a","other_targets":["x"],"selected_targets":["y"]},{"version":"v1","source":"b","other_targets":["y"],"selected_targets":["x"]}])
        self.assertEqual(r["other_versions"][0]["audit"]["duplicate_edges"],[{"source":"a","target":"x","count":2}])
    def test_exact_types(self):
        r=audit(spec([True,1,1.0,"1",False,0,0.0],[True,1,1.0,"1",False,0,0.0],
                     [(x,x,"v2") for x in [True,1,1.0,"1",False,0,0.0]],cardinality="one_to_one"))
        self.assertTrue(r["valid"])
        self.assertEqual(r["selected"]["counts"]["unique_valid_edges"],7)
    def test_unknown_vocab_and_version(self):
        r=audit(spec(["a"],["x"],[("unknown","x","v2"),("a","bad","v2")]))
        self.assertFalse(r["valid"])
        self.assertEqual(r["selected"]["unmapped_sources"],["a"])
        self.assertEqual(r["selected"]["uncovered_targets"],["x"])
        self.assertEqual(len(r["selected"]["unknown_edges"]),2)
        self.assertFalse(audit(spec(["a"],["x"],[("a","x","v1")]))["valid"])
    def test_no_inference_of_absent_edges(self):
        r=audit(spec(["a","b"],["a","b"],[("a","a","v2")]))
        self.assertEqual(r["selected"]["unmapped_sources"],["b"])
        self.assertEqual(r["selected"]["uncovered_targets"],["b"])
        self.assertFalse(r["valid"])
    def test_refuse_invalid_types(self):
        for value in [None,{},[],float("nan"),float("inf"),"\ud800",10**5000]:
            with self.subTest(value=type(value).__name__):
                with self.assertRaises(ValueError):
                    audit(spec([value],["x"],[]))
        for x in [1,None,""]:
            with self.assertRaises(ValueError):
                audit(spec(["a"],["x"],[("a","x",x)]))
    def test_refuse_duplicate_vocab(self):
        with self.assertRaisesRegex(ValueError,"duplicate_category"):
            audit(spec(["a","a"],["x"],[]))
        with self.assertRaisesRegex(ValueError,"duplicate_category"):
            audit(spec([0.0,-0.0],["x"],[]))
    def test_bounds_and_strict_schema(self):
        with self.assertRaises(ValueError): audit(spec(list(range(MAX_CATEGORIES+1)),["x"],[]))
        with self.assertRaises(ValueError): audit(spec(["a"],["x"],[("a","x","v2")]*(MAX_EDGES+1)))
        with self.assertRaises(ValueError): audit(spec(["a"],["x"],[],cardinality="fuzzy"))
        broken=spec(["a"],["x"],[("a","x","v2")]);broken["edges"][0]["ignored"]=True
        with self.assertRaises(ValueError):audit(broken)
    def test_deterministic_under_input_reordering(self):
        s=spec(["b","a"],["y","x"],[("a","x","v1"),("a","y","v2"),("b","x","v2")])
        a=audit(s);s["source_vocab"].reverse();s["target_vocab"].reverse();s["edges"].reverse()
        self.assertEqual(a,audit(s))
    def test_cli_and_strict_json(self):
        argv=[sys.executable,str(Path(__file__).with_name("crosswalk.py"))]
        raw=json.dumps(spec(["a"],["x"],[("a","x","v2")])).encode()
        a=subprocess.run(argv,input=raw,capture_output=True,check=True)
        b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout)
        self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for raw in [b'{"a":1,"a":2}',b'{"a":NaN}',b'\xff',b' '* (MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=raw,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("error",json.loads(r.stdout))
            self.assertEqual(r.stderr,b"")
if __name__ == "__main__": unittest.main()

