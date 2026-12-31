"""Synthetic exact event correspondence and independent rational point oracle."""
import hashlib,json,pathlib,random,subprocess,sys,unittest
from fractions import Fraction as F
P=pathlib.Path(__file__).with_name("correspondence.py")
def model():
    return {"reference_timebase":"1/1000","window_start":0,"window_end":20,"rounding":"nearest_even","clocks":[
        {"id":"a","timebase":"1/1000","epochs":[{"id":"first","anchors":[{"local":0,"reference":0},{"local":4,"reference":4}]},{"id":"second","anchors":[{"local":4,"reference":4},{"local":8,"reference":10}]}],"segments":[{"id":"s0","start":2,"end":7}]},
        {"id":"b","timebase":"1/1000","epochs":[{"id":"whole","anchors":[{"local":0,"reference":0},{"local":20,"reference":20}]}],"segments":[{"id":"s0","start":3,"end":9}]}]}
def event(c,e,t):return {"clock_id":c,"event_id":e,"local_tick":t}
def pair(id,l,r,expected="0",tol="0",lc="a",rc="b"):return {"id":id,"left":{"clock_id":lc,"event_id":l},"right":{"clock_id":rc,"event_id":r},"expected_offset_ticks":expected,"tolerance_ticks":tol}
def req(e,p,m=None):return {"model":m or model(),"events":e,"pairs":p}
def cli(x):
    p=subprocess.run([sys.executable,"-I","-B",str(P)],input=x if isinstance(x,bytes) else json.dumps(x).encode(),capture_output=True,timeout=30)
    return p.returncode,json.loads(p.stdout)
class Cases(unittest.TestCase):
    def ok(self,x):
        c,p=cli(x);self.assertEqual(c,0,p);self.assertEqual(p["B_model_invocations"],1);return p
    def refuse(self,x,reason):
        c,p=cli(x);self.assertEqual(c,2,p);self.assertEqual(p["error"],reason);self.assertNotIn("pairs",p)
    def test_exact_projection_and_inclusive_tolerance(self):
        p=self.ok(req([event("a","x",5),event("b","y",6)],[pair("p","x","y","1/4","1/4")]))
        x=p["pairs"][0];self.assertEqual(x["left"]["projected_reference_ticks"],"11/2");self.assertEqual(x["right"]["projected_reference_ticks"],"6")
        self.assertEqual(x["observed_offset_ticks"],"1/2");self.assertEqual(x["residual_ticks"],"1/4");self.assertEqual(x["residual_seconds"],"1/4000")
        self.assertEqual(x["status"],"within_tolerance");self.assertEqual(x["left"]["epoch_id"],"second")
    def test_shared_boundary_negative_offset(self):
        p=self.ok(req([event("a","x",4),event("b","y",3)],[pair("p","x","y")]))
        x=p["pairs"][0];self.assertEqual(x["left"]["epoch_id"],"second")
        self.assertEqual(x["observed_offset_ticks"],"-1");self.assertEqual(x["status"],"outside_tolerance")
    def test_unmapped_support_and_missing(self):
        p=self.ok(req([event("a","end",7),event("b","ok",5),event("a","outside",8)],[pair("p","end","ok"),pair("q","outside","ok"),pair("r","missing","ok")]))
        self.assertEqual([x["status"] for x in p["pairs"]],["unresolved"]*3)
        self.assertEqual([x["left"]["reason"] for x in p["pairs"]],["outside_declared_support","outside_epoch_support","missing_event"])
        self.assertTrue(all(x["residual_ticks"] is None for x in p["pairs"]))
    def test_local_gap_unknown_and_duplicate(self):
        m=model();m["clocks"][0]["epochs"][1]={"id":"late","anchors":[{"local":6,"reference":6},{"local":10,"reference":10}]};m["clocks"][0]["segments"]=[{"id":"s1","start":2,"end":4},{"id":"s2","start":6,"end":9}]
        p=self.ok(req([event("a","gap",5),event("a","dup",2),event("a","dup",3),event("b","ok",5),event("c","u",3)],
          [pair("gap","gap","ok"),pair("dup","dup","ok"),pair("unknown","u","ok",lc="c")],m))
        self.assertEqual([x["left"]["reason"] for x in p["pairs"]],["local_epoch_gap","duplicate_event_id","unknown_clock"])
        self.assertEqual(p["pairs"][1]["left"]["candidate_event_indices"],[1,2])
    def test_repeated_correspondence_explicit(self):
        p=self.ok(req([event("a","x",5),event("b","y",6)],[pair("p","x","y"),pair("q","x","y","1/2","0")]))
        self.assertEqual([x["reason"] for x in p["pairs"]],["duplicate_correspondence"]*2)
        self.assertTrue(all(x["observed_offset_ticks"] is None for x in p["pairs"]))
    def test_refusals(self):
        m=model();m["clocks"][0]["epochs"][1]["anchors"][0]["reference"]=5;self.refuse(req([], [pair("p","x","y")],m),"model_refused")
        self.refuse(req([], [pair("p","x","y",tol="-1")]),"negative_tolerance")
        self.refuse(req([], [pair("p","x","y",rc="a")]),"same_clock_pair")
        self.refuse(req([], [pair("p","x","y"),pair("p","u","v")]),"duplicate_pair_id")
        self.refuse(req([event("a","x",True)],[pair("p","x","y")]),"invalid_request")
        self.refuse(b'{"events":[],"events":[]}',"duplicate_json_key")
        self.refuse(b" "*262145,"input_limit")
    def test_bounds_and_overlap(self):
        m=model();m["clocks"][0]["segments"].append({"id":"s1","start":4,"end":6})
        events=[event("a",f"x{i}",5) for i in range(128)]+[event("b",f"y{i}",6) for i in range(128)]
        pairs=[pair(f"p{i}",f"x{i}",f"y{i}") for i in range(128)]
        p=self.ok(req(events,pairs,m));self.assertEqual(p["summary"]["outside_tolerance"],128)
        self.assertEqual(p["pairs"][0]["left"]["supporting_segment_ids"],["s0","s1"])
        self.refuse(req(events+[event("a","extra",5)],pairs,m),"event_limit")
        self.refuse(req(events,pairs+[pair("extra","x0","y0")],m),"pair_limit")
    def test_seeded_exact_endpoint_oracle(self):
        rng=random.Random(1703)
        for _ in range(24):
            slope_num=rng.randint(3,12);slope_den=4
            m=model();m["window_end"]=50
            m["clocks"][0]["epochs"]=[{"id":"linear","anchors":[{"local":-4,"reference":-4},{"local":4,"reference":-4+2*slope_num}]}]
            m["window_start"]=-20;m["clocks"][0]["segments"]=[{"id":"s0","start":-4,"end":4}]
            m["clocks"][1]["epochs"]=[{"id":"whole","anchors":[{"local":-20,"reference":-20},{"local":50,"reference":50}]}];m["clocks"][1]["segments"]=[{"id":"s0","start":-20,"end":50}]
            x=rng.randint(-4,3);y=rng.randint(-10,10);expected=F(rng.randint(-4,4),4);tol=F(rng.randint(0,4),4)
            p=self.ok(req([event("a","x",x),event("b","y",y)],[pair("p","x","y",str(expected),str(tol))],m))["pairs"][0]
            ax=F(-4)+F(x+4)*F(slope_num,slope_den);offset=F(y)-ax;residual=offset-expected
            self.assertEqual(p["left"]["projected_reference_ticks"],str(ax));self.assertEqual(p["observed_offset_ticks"],str(offset));self.assertEqual(p["residual_ticks"],str(residual))
            self.assertEqual(p["status"],"within_tolerance" if abs(residual)<=tol else "outside_tolerance")
if __name__=="__main__":unittest.main()
