import json,sys,subprocess,pathlib,unittest,random
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("edit_continuity.py").read_text()
def cli(req=None,raw=None):
    r=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True,timeout=8)
    return r.returncode,json.loads(r.stdout)
def src(id,tb,length):return {"id":id,"timebase":tb,"length_ticks":length}
def edit(id,source,a,b,d):return {"id":id,"source_id":source,"source_in":a,"source_out":b,"destination_start":d}
def req(s,e,dt="1/30",length=10):return {"sources":s,"edits":e,"destination_timebase":dt,"destination_length_ticks":length}
class Test(unittest.TestCase):
    def test_contiguous(self):
        a=req([src("s","1/60",20),src("t","1/30",20)],[edit("a","s",2,10,0),edit("b","t",4,10,4)])
        rc,o=cli(a);self.assertEqual(rc,0);self.assertEqual(o["status"],"pass")
        self.assertEqual([x["destination_end"] for x in o["edits"]],["4","10"]);self.assertEqual(o["destination"]["covered_ticks"],"10");self.assertEqual(o["conservation"]["source_duration_seconds"],"1/3")
    def test_fractional(self):
        rc,o=cli(req([src("s","1001/30000",10)],[edit("a","s",0,1,0)],"1/30",2));self.assertEqual(rc,0);self.assertEqual(o["status"],"review_required")
        self.assertFalse(o["edits"][0]["destination_end_aligned"]);self.assertEqual(o["edits"][0]["destination_end"],"1001/1000");self.assertEqual(o["destination"]["gap_ticks"],"999/1000")
    def test_overlap_reuse(self):
        rc,o=cli(req([src("s","1/30",10)],[edit("a","s",0,6,1),edit("b","s",0,6,2),edit("c","s",1,3,3)],length=10))
        self.assertEqual(rc,0);d=o["destination"];self.assertEqual(d["covered_ticks"],"7");self.assertEqual(d["gap_ticks"],"3");self.assertEqual(d["overlap_excess_ticks"],"7");self.assertEqual(d["max_depth"],3)
        self.assertEqual(o["sources"][0]["reused_source_ticks"],"8");self.assertEqual(o["conservation"]["destination_duration_ticks"],"14")
    def test_discrete_oracle(self):
        r=random.Random(1756)
        for case in range(48):
            length=20;n=r.randrange(1,9);items=[];counts=[0]*length;source_counts=[0]*length
            for j in range(n):
                duration=r.randrange(1,6);start=r.randrange(length-duration+1);a=r.randrange(length-duration+1)
                items.append(edit(str(j),"s",a,a+duration,start))
                for k in range(start,start+duration):counts[k]+=1
                for k in range(a,a+duration):source_counts[k]+=1
            rc,o=cli(req([src("s","1/30",length)],items,length=length));self.assertEqual(rc,0)
            d=o["destination"];self.assertEqual(int(d["covered_ticks"]),sum(v>0 for v in counts));self.assertEqual(int(d["gap_ticks"]),sum(v==0 for v in counts));self.assertEqual(int(d["overlap_excess_ticks"]),sum(max(0,v-1) for v in counts));self.assertEqual(d["max_depth"],max(counts))
            self.assertEqual(int(o["sources"][0]["reused_source_ticks"]),sum(max(0,v-1) for v in source_counts))
            for region in d["regions"]:
                lo,hi=int(region["start"]),int(region["end"]);active=region["active_edit_ids"]
                self.assertTrue(all(len(active)==counts[k] for k in range(lo,hi)))
    def test_bounds(self):
        a=req([src("s","1/1",10**9)],[edit(str(i),"s",i,i+1,i) for i in range(128)],"1/1",10**9)
        rc,o=cli(a);self.assertEqual(rc,0);self.assertEqual(o["destination"]["gap_ticks"],str(10**9-128));self.assertEqual(o["conservation"]["destination_duration_ticks"],"128")
    def test_refusals(self):
        a=req([src("s","1/30",10)],[edit("a","s",0,1,0)])
        for update in [{"sources":[]},{"sources":[src("s","0/1",10)]},{"sources":[src("s","1/0",10)]},{"sources":[src("s","1/30",10)]*2},{"edits":[]},{"edits":[edit("a","unknown",0,1,0)]},{"edits":[edit("a","s",0,0,0)]},{"edits":[edit("a","s",2,1,0)]},{"edits":[edit("a","s",-1,1,0)]},{"edits":[edit("a","s",0,11,0)]},{"edits":[edit("a","s",0,1,10)]},{"edits":[edit("a","s",0,1,9),edit("a","s",0,1,0)]},{"destination_length_ticks":True},{"destination_timebase":"1.0"},{"edits":[edit(str(i),"s",0,1,0) for i in range(129)]}]:
            self.assertEqual(cli({**a,**update})[0],2)
        self.assertEqual(cli(raw=b'{"sources":[],"sources":[]}'),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
