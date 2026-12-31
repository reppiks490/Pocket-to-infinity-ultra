"""Fixed clock epoch projection CLI and independent fractional occupancy oracles."""
import copy,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
CLI_COUNT=0
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("piecewise_clock.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def epoch(id,aa):return {"id":id,"anchors":[{"local":x,"reference":y} for x,y in aa]}
def clock(id,ee,ss,tb="1/1000"):
    return {"id":id,"timebase":tb,"epochs":ee,"segments":[{"id":"s"+str(i),"start":a,"end":b} for i,(a,b) in enumerate(ss)]}
def req(clocks,start=0,end=10,mode="nearest_even",tb="1/1000"):
    return {"reference_timebase":tb,"window_start":start,"window_end":end,"rounding":mode,"clocks":clocks}
def run(r):
    rc,o=invoke(r);assert rc==0,(rc,o);return o
class PiecewiseTests(unittest.TestCase):
    def test_adjacent_epochs_segment_split(self):
        a=clock("a",[epoch("first",[(0,0),(4,4)]),epoch("second",[(4,4),(6,7),(8,10)])],[(2,7)])
        b=clock("b",[epoch("whole",[(0,0),(10,10)])],[(3,9)])
        out=run(req([a,b]));s=out["clocks"][0]["segments"][0]
        self.assertEqual((s["source_duration_ticks"],s["projected_duration_ticks"],s["rounded_duration_ticks"]),("5","13/2","6"))
        self.assertEqual([(p["epoch_id"],p["local_start"],p["local_end"],p["exact_start"],p["exact_end"]) for p in s["pieces"]],[("first",2,4,"2","4"),("second",4,7,"4","17/2")])
        self.assertEqual(s["rounding_duration_residual_ticks"],"-1/2")
        self.assertEqual(out["exact_coverage"]["all_clocks_covered_ticks"],"11/2")
        self.assertEqual(out["rounded_coverage"]["all_clocks_covered_ticks"],"5")
        self.assertEqual(out["exact_coverage"]["covered_ticks"],"7")
        self.assertTrue(s["source_partition_conserved"])
    def test_unsupported_gap_and_admitted_disjoint_segments(self):
        a=clock("a",[epoch("e0",[(0,0),(3,3)]),epoch("e1",[(5,5),(8,8)])],[(2,6)])
        rc,o=invoke(req([a],0,8));self.assertEqual(rc,2);self.assertEqual(o["error"],"unsupported_local_gap")
        self.assertEqual(o["unsupported_start"],3)
        a["segments"]=[{"id":"s0","start":0,"end":3},{"id":"s1","start":5,"end":8}]
        o=run(req([a],0,8));self.assertEqual(o["exact_coverage"]["covered_ticks"],"6")
        self.assertEqual(o["exact_coverage"]["gap_ticks"],"2")
        self.assertEqual(o["clocks"][0]["source_support"]["union_ticks"],"6")
    def test_overlap_inconsistent_and_extrapolation_refusals(self):
        a=clock("a",[epoch("e0",[(0,0),(4,4)]),epoch("e1",[(4,4),(8,8)])],[(0,8)])
        r=req([a],0,8)
        mutations=(
          (lambda z:z["clocks"][0]["epochs"][1]["anchors"][0].update(reference=5),"shared_boundary_inconsistent"),
          (lambda z:z["clocks"][0]["epochs"][1]["anchors"][0].update(local=3),"overlapping_local_epochs"),
          (lambda z:z["clocks"][0]["epochs"][1]["anchors"][0].update(local=5,reference=3),"overlapping_reference_epochs"),
          (lambda z:z["clocks"][0]["epochs"][1]["anchors"].insert(1,{"local":6,"reference":7}),"inconsistent_anchors"),
          (lambda z:z["clocks"][0]["segments"][0].update(end=9),"unsupported_extrapolation"),
          (lambda z:z.update(window_end=7),"projected_outside_window"),
          (lambda z:z["clocks"][0]["epochs"][1].update(id="e0"),"duplicate_epoch_id"),
          (lambda z:z["clocks"][0]["segments"][0].update(start=True),"invalid_request"))
        for mutate,reason in mutations:
            z=copy.deepcopy(r);mutate(z);rc,o=invoke(z);self.assertEqual(rc,2);self.assertEqual(o["error"],reason)
        self.assertEqual(invoke(None,raw='{"clocks":[],"clocks":[]}')[0],2)
    def test_negative_rounding_and_collapse(self):
        a=clock("a",[epoch("e0",[(0,-2),(8,0)])],[(0,1),(2,6)])
        for mode,pair in (("floor",(-2,-2)),("ceil",(-2,-1)),("nearest_even",(-2,-2))):
            o=run(req([a],-2,2,mode));p=o["clocks"][0]["segments"][0]["pieces"][0]
            self.assertEqual((p["rounded_start"],p["rounded_end"]),pair)
            self.assertEqual(p["collapsed"],pair[0]==pair[1])
        o=run(req([a],-2,2));self.assertEqual(o["clocks"][0]["source_support"]["union_ticks"],"5")
    def test_rational_nominal_scale(self):
        a=clock("a",[epoch("e0",[(0,0),(30,1001)])],[(0,30)],"1001/30000")
        e=run(req([a],0,1001))["clocks"][0]["epochs"][0]
        self.assertEqual((e["nominal_slope"],e["slope"],e["drift_ppm"]),("1001/30","1001/30","0"))
    def test_independent_fractional_occupancy(self):
        rng=random.Random(617)
        for _ in range(24):
            cs=[];intervals=[];totals=[]
            for j in range(2):
                s0,s1=rng.choice([F(1,2),F(1),F(3,2)]),rng.choice([F(1,2),F(1),F(3,2)])
                offset=rng.randrange(-2,3);middle=offset+4*s0;end=middle+4*s1
                segs=[tuple(sorted(rng.sample(range(9),2))) for _ in range(rng.randrange(4))]
                cs.append(clock("c"+str(j),[epoch("e0",[(0,offset),(4,int(middle))]),epoch("e1",[(4,int(middle)),(8,int(end))])],segs))
                def independent_map(t):return F(offset)+sum((s0 if k<4 else s1 for k in range(t)),F(0))
                intervals.append([(independent_map(a),independent_map(b)) for a,b in segs])
                totals.append(sum((s0 if k<4 else s1 for a,b in segs for k in range(a,b)),F(0)))
            out=run(req(cs,-3,16));union=shared=excess=F(0)
            for k in range(-6,32):
                mid=F(2*k+1,4);counts=[sum(a<=mid<b for a,b in xs) for xs in intervals]
                active=sum(v>0 for v in counts);union+=F(active>0,2);shared+=F(active==2,2);excess+=F(max(0,sum(counts)-1),2)
            ec=out["exact_coverage"]
            self.assertEqual(tuple(F(ec[k]) for k in ("covered_ticks","all_clocks_covered_ticks","interval_overlap_excess_ticks")),(union,shared,excess))
            self.assertEqual([F(c["projected_interval_total_ticks"]) for c in out["clocks"]],totals)
    def test_per_epoch_union_and_overlap_conservation(self):
        a=clock("a",[epoch("e0",[(0,0),(4,4)]),epoch("e1",[(4,4),(8,10)])],[(1,6),(3,7)])
        o=run(req([a],0,10));c=o["clocks"][0]
        self.assertEqual(c["source_support"]["union_ticks"],"6")
        self.assertEqual(c["source_support"]["interval_total_ticks"],"9")
        e0,e1=c["epochs"]
        self.assertEqual((e0["support"]["source_union_ticks"],e0["support"]["projected_union_ticks"],e0["support"]["projected_overlap_excess_ticks"]),("3","3","1"))
        self.assertEqual((e1["support"]["source_union_ticks"],e1["support"]["projected_union_ticks"],e1["support"]["projected_overlap_excess_ticks"]),("3","9/2","3"))
        self.assertEqual(o["exact_coverage"]["covered_ticks"],"15/2")
    def test_piece_and_segment_boundary(self):
        a=clock("a",[epoch("e0",[(0,0),(1,1)]),epoch("e1",[(1,1),(2,2)])],[(0,2)]*128)
        o=run(req([a],0,2));self.assertEqual(o["piece_count"],256);self.assertEqual(o["exact_coverage"]["covered_ticks"],"2")
        a["segments"].append({"id":"extra","start":0,"end":2});self.assertEqual(invoke(req([a],0,2))[1]["error"],"segment_limit")
        a=clock("a",[epoch("e0",[(0,0),(1,1)]),epoch("e1",[(1,1),(2,2)]),epoch("e2",[(2,2),(3,3)])],[(0,3)]*86)
        self.assertEqual(invoke(req([a],0,3))[1]["error"],"piece_limit")
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(PiecewiseTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
