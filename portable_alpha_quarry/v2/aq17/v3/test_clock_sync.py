"""Tests of fixed synthetic clock projection CLI, including independent occupancy."""
import copy,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
CLI_COUNT=0
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("clock_sync.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def clock(id,tb,anchors,segs):
    return {"id":id,"timebase":tb,"anchors":[{"local":a,"reference":b} for a,b in anchors],"segments":[{"id":f"s{i}","start":a,"end":b} for i,(a,b) in enumerate(segs)]}
def req(clocks,start=0,end=10,mode="nearest_even",tb="1/1000"):
    return {"reference_timebase":tb,"window_start":start,"window_end":end,"rounding":mode,"clocks":clocks}
def run(r):
    rc,out=invoke(r);assert rc==0,(rc,out);return out
class SyncTests(unittest.TestCase):
    def test_exact_affine_drift_rounding_and_overlap(self):
        r=req([clock("capture","1/1000",[(0,0),(5,5),(10,10)],[(0,6),(4,8)]),
               clock("annotation","1/1000",[(0,1),(2,4),(4,7)],[(1,3)])])
        out=run(r);a,b=out["clocks"]
        self.assertEqual((b["slope"],b["offset_ticks"],b["drift_ppm"]),("3/2","1","500000"))
        self.assertTrue(all(x["residual_ticks"]=="0" for x in b["anchors"]))
        s=b["segments"][0];self.assertEqual((s["exact_start"],s["exact_end"],s["rounded_start"],s["rounded_end"]),("5/2","11/2",2,6))
        self.assertEqual((s["start_rounding_residual_seconds"],s["end_rounding_residual_seconds"]),("-1/2000","1/2000"))
        c=out["exact_coverage"]
        self.assertEqual((c["covered_ticks"],c["gap_ticks"],c["all_clocks_covered_ticks"],c["clock_overlap_excess_ticks"],c["interval_overlap_excess_ticks"]),("8","2","3","3","5"))
        self.assertEqual(out["rounded_coverage"]["all_clocks_covered_ticks"],"4")
    def test_negative_offset_and_clipping(self):
        r=req([clock("a","1/1000",[(0,-4),(8,4)],[(0,2),(2,7),(7,8)]),clock("b","1/1000",[(0,0),(4,4)],[(0,4)])],-1,3)
        a=run(r)["clocks"][0]
        self.assertEqual(a["offset_ticks"],"-4")
        self.assertIsNone(a["segments"][0]["clipped_start"])
        self.assertEqual((a["segments"][1]["clipped_start"],a["segments"][1]["clipped_end"],a["segments"][1]["omitted_ticks"]),("-1","3","1"))
        self.assertIsNone(a["segments"][2]["clipped_start"])
    def test_empty_clock_and_projection_collapse(self):
        r=req([clock("a","1/1000",[(0,0),(8,2)],[(0,1)]),clock("b","1/1000",[(0,0),(8,8)],[])],0,2)
        out=run(r)
        self.assertEqual(out["exact_coverage"]["all_clocks_covered_ticks"],"0")
        self.assertEqual(out["exact_coverage"]["covered_ticks"],"1/4")
        self.assertEqual(out["rounded_coverage"]["covered_ticks"],"0")
        self.assertTrue(out["clocks"][0]["segments"][0]["collapsed"])
    def test_nominal_equal_rational_timebase(self):
        r=req([clock("a","1001/30000",[(0,0),(30,1001)],[(0,30)]),clock("b","1/1000",[(0,0),(1001,1001)],[(1,1000)])],0,1001)
        a=run(r)["clocks"][0];self.assertEqual((a["nominal_slope"],a["slope"],a["drift_ppm"]),("1001/30","1001/30","0"))
    def test_refusals(self):
        r=req([clock("a","1/1000",[(0,0),(2,2),(4,4)],[(0,4)]),clock("b","1/1000",[(0,0),(4,4)],[(0,4)])],0,4)
        for mutation in (
          lambda x:x["clocks"][0]["anchors"][1].update(reference=3),
          lambda x:x["clocks"][0]["anchors"][1].update(local=0),
          lambda x:x["clocks"][0]["segments"][0].update(end=5),
          lambda x:x["clocks"][0]["segments"][0].update(start=4),
          lambda x:x["clocks"][0]["segments"][0].update(start=True),
          lambda x:x["clocks"][0].update(timebase="1/0"),
          lambda x:x["clocks"][1].update(id="a"),
          lambda x:x.update(rounding="nearest"),
          lambda x:x.update(window_end=0)):
            z=copy.deepcopy(r);mutation(z);self.assertEqual(invoke(z)[0],2)
        self.assertEqual(invoke(None,raw='{"clocks":[],"clocks":[]}')[0],2)
    def test_independent_half_grid_oracles(self):
        rng=random.Random(177)
        for _ in range(24):
            cs=[];projected=[]
            for j in range(3):
                scale=rng.choice([F(1,2),F(1),F(3,2)]);offset=rng.randrange(-3,3)
                segs=[tuple(sorted(rng.sample(range(9),2))) for _ in range(rng.randrange(5))]
                cs.append(clock("c"+str(j),"1/1000",[(0,offset),(8,int(offset+scale*8))],segs))
                projected.append([(offset+scale*a,offset+scale*b) for a,b in segs])
            out=run(req(cs,-2,9))
            union=allc=clockex=interex=F(0)
            for k in range(-4,18):
                mid=F(2*k+1,4);counts=[sum(a<=mid<b for a,b in xs) for xs in projected]
                active=sum(v>0 for v in counts);total=sum(counts)
                union+=F(active>0,2);allc+=F(active==3,2);clockex+=F(max(0,active-1),2);interex+=F(max(0,total-1),2)
            c=out["exact_coverage"]
            self.assertEqual(tuple(F(c[k]) for k in ("covered_ticks","all_clocks_covered_ticks","clock_overlap_excess_ticks","interval_overlap_excess_ticks")),(union,allc,clockex,interex))
    def test_rounding_modes_and_anchor_residual(self):
        c=clock("x","1/1000",[(0,-2),(8,2)],[(1,3)])
        d=clock("y","1/1000",[(0,-2),(8,6)],[])
        for mode,pair in (("floor",(-2,-1)),("ceil",(-1,0)),("nearest_even",(-2,0))):
            r=run(req([c,d],-2,2,mode=mode))["clocks"][0]["segments"][0]
            self.assertEqual((r["rounded_start"],r["rounded_end"]),pair)
        broken=clock("x","1/1000",[(0,0),(2,3),(4,4)],[])
        rc,r=invoke(req([broken,d],-2,4))
        self.assertEqual(rc,2)
        self.assertEqual((r["error"],r["residual_ticks"],r["local"]),("inconsistent_anchors","1",2))
    def test_boundaries(self):
        a=clock("a","1/1000",[(0,0),(128,128)],[(i,i+1) for i in range(128)])
        b=clock("b","1/1000",[(0,0),(128,128)],[])
        r=req([a,b],0,128);self.assertEqual(run(r)["exact_coverage"]["covered_ticks"],"128")
        r["clocks"][1]["segments"].append({"id":"extra","start":0,"end":1});self.assertEqual(invoke(r)[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SyncTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
