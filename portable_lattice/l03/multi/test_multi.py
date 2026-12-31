import datetime as dt,itertools,json,subprocess,sys,unittest
from portable_lattice.l03.multi.multi_coverage import audit,MAX_SOURCES,MAX_TOTAL_OBSERVATIONS,MAX_INPUT_BYTES

START="2026-01-01T00:00:00Z"
def t(x):return (dt.datetime(2026,1,1)+dt.timedelta(seconds=x)).isoformat(timespec="seconds")+"Z"
def req(sources,step=10,length=45):
    return dict(start=START,end=t(length),step_seconds=step,sources=[dict(source_id=i,observations=[t(x) for x in v]) for i,v in sources])
class MultiTests(unittest.TestCase):
    def test_overlap_exclusive_gap_and_errors(self):
        r=audit(req([("B",[0,10,20,20,21,-1,45]),("A",[0,20,40])]))
        self.assertEqual(r["counts"],{"expected":5,"union":4,"common":2,"uncovered":1})
        self.assertEqual(r["source_exclusive"],[{"source_id":"A","count":1},{"source_id":"B","count":1}])
        self.assertEqual(r["pairwise"],[{"left":"A","right":"B","intersection":2}])
        self.assertEqual(r["all_source_gaps"],[{"start":t(30),"end":t(40),"buckets":1}])
        a,b=r["sources"];self.assertEqual(a["source_id"],"A");self.assertEqual(b["receipt"]["duplicate_on_grid_observations"],1)
        self.assertEqual(b["receipt"]["off_grid_observations"],1);self.assertEqual(b["receipt"]["out_of_window_observations"],2)
    def test_zero_length(self):
        r=audit(req([("A",[0]),("B",[])],length=0))
        self.assertEqual(r["counts"],dict(expected=0,union=0,common=0,uncovered=0))
        self.assertIsNone(r["union_fraction"]);self.assertIsNone(r["common_fraction"])
        self.assertEqual(r["sources"][0]["receipt"]["out_of_window_observations"],1)
    def test_single_source_and_empty(self):
        r=audit(req([("A",[0,0,10])]))
        self.assertEqual(r["counts"],dict(expected=5,union=2,common=2,uncovered=3));self.assertEqual(r["pairwise"],[])
        self.assertEqual(audit(req([("A",[]),("B",[])]))["counts"]["uncovered"],5)
    def test_partial_final_gap(self):
        r=audit(req([("A",[0,10,20,30])]))
        self.assertEqual(r["all_source_gaps"],[dict(start=t(40),end=t(45),buckets=1)])
    def test_determinism(self):
        x=req([("B",[10,0]),("A",[10,20])]);r=audit(x);x["sources"].reverse()
        self.assertEqual(r,audit(x))
    def test_duplicate_sources_or_bad_grid(self):
        for x in [req([]),req([("a",[]),("a",[])]),req([("",[])]),req([("a",[])],step=True),req([("a",[])],step=0),req([("a",[])],length=-1)]:
            with self.assertRaises(ValueError):audit(x)
        x=req([("a",[])]);x["sources"][0]["step_seconds"]=1
        with self.assertRaises(ValueError):audit(x)
        x=req([("a",[])]);x["sources"][0]["observations"]=["2026-01-01T00:00:00+00:00"]
        with self.assertRaises(ValueError):audit(x)
    def test_bounds(self):
        with self.assertRaises(ValueError):audit(req([(str(i),[]) for i in range(MAX_SOURCES+1)]))
        with self.assertRaises(ValueError):audit(req([("a",[0]*(MAX_TOTAL_OBSERVATIONS+1))]))
        with self.assertRaises(ValueError):audit(req([("a",[])],step=1,length=10001))
    def test_integer_grid_oracle(self):
        for length,step in [(0,2),(1,2),(5,2),(6,2),(9,3)]:
            expected=set(range(0,length,step))
            candidates=[-1,0,1,2,3,4,5,6,7,8,9]
            for k in range(12):
                streams=[(str(i),[x for x in candidates if (x+k+i*2)%(i+2)==0]) for i in range(3)]
                sets=[expected&set(v) for _,v in streams]
                r=audit(req(streams,step,length))
                union=set.union(*sets);common=set.intersection(*sets)
                self.assertEqual(r["counts"],dict(expected=len(expected),union=len(union),common=len(common),uncovered=len(expected-union)))
                for row,(i,j) in zip(r["pairwise"],itertools.combinations(range(3),2)):
                    self.assertEqual(row["intersection"],len(sets[i]&sets[j]))
                for count in r["multiplicity_histogram"]:
                    self.assertEqual(count["buckets"],sum(sum(x in s for s in sets)==count["sources"] for x in expected))
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l03.multi.multi_coverage"]
        raw=json.dumps(req([("a",[0]),("b",[10])])).encode()
        a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

