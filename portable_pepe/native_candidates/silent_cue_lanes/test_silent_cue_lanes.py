import csv, io, random, unittest
from silent_cue_lanes import pack
def cue(i,s,e,t="Original silent cue"):return {"id":i,"start":s,"end":e,"text":t}
class Tests(unittest.TestCase):
    def test_random(self):
        rng=random.Random(602)
        cases=0
        for _ in range(192):
            d=80;rows=[]
            for i in range(rng.randrange(0,30)):
                s=rng.randrange(d);e=rng.randrange(s+1,d+1);rows.append(cue("C"+str(i),s,e,"Original 🐸\nmetadata"))
            r=pack({"duration_frames":d,"cues":rows})
            peak=max(sum(x["start"]<=f<x["end"] for x in rows) for f in range(d))
            self.assertEqual(r["lane_count"],peak)
            for lane in range(1,peak+1):
                times=[(x["start"],x["end"]) for x in r["assignments"] if x["lane"]==lane]
                self.assertTrue(all(a[1]<=b[0] for a,b in zip(times,times[1:])))
            self.assertEqual({x["id"]:{k:v for k,v in x.items() if k!="lane"} for x in r["assignments"]},{x["id"]:x for x in rows})
            rd=list(csv.DictReader(io.StringIO(r["timing_csv"])))
            self.assertEqual([(j["id"],int(j["start_frame"]),int(j["end_frame_exclusive"]),int(j["lane"])) for j in rd],[(x["id"],x["start"],x["end"],x["lane"]) for x in r["assignments"]])
            self.assertEqual(r,pack({"duration_frames":d,"cues":rows[::-1]}));cases+=1
        print("Independent discrete-frame peak and lane checks:",cases)
    def test_limits(self):
        r=pack({"duration_frames":10**6,"cues":[cue("C"+str(i),0,10**6) for i in range(512)]})
        self.assertEqual(r["lane_count"],512)
        r=pack({"duration_frames":2,"cues":[cue("A",0,1),cue("B",1,2,"") ]})
        self.assertEqual(r["lane_count"],1)
    def test_refusals(self):
        c=cue("C",0,1)
        bad=[None,{},{"duration_frames":0,"cues":[]},{"duration_frames":True,"cues":[]},{"duration_frames":1,"cues":[c,c]},{"duration_frames":1,"cues":[cue("=1",0,1)]},{"duration_frames":1,"cues":[cue("C",1,1)]},{"duration_frames":1,"cues":[cue("C",0,2)]},{"duration_frames":1,"cues":[cue("C",False,1)]},{"duration_frames":1,"cues":[cue("C",0,1,"\ud800")]},{"duration_frames":1,"cues":[cue("C",0,1,"a"*1025)]},{"duration_frames":1,"cues":[cue("C"+str(i),0,1) for i in range(513)]}]
        for a in bad:
            with self.assertRaises(ValueError):pack(a)
        print("Refusals:",len(bad))
if __name__=="__main__":unittest.main()
