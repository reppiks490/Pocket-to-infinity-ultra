import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("cue_coverage.py")
def run(frames,rate,cues):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"frames":frames,"sample_rate":rate,"cues":[{"id":i,"start_frame":s,"end_frame":e} for i,s,e in cues]}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class Cues(unittest.TestCase):
    def test_overlap(self):
        rc,x=run(48000,48000,[("a",0,24000),("b",12000,36000)])
        self.assertEqual(rc,0)
        self.assertEqual((x["covered_frames"],x["overlap_frames"],x["uncovered_frames"]),(36000,12000,12000))
        self.assertEqual(x["covered_seconds"],"3/4")
        self.assertEqual(x["gaps"],[{"start_frame":36000,"end_frame":48000,"start_seconds":"3/4","end_seconds":"1"}])
    def test_touching(self):
        _,x=run(4,3,[("a",0,2),("b",2,4)])
        self.assertEqual(x["overlap_frames"],0);self.assertEqual(x["covered_seconds"],"4/3");self.assertEqual(x["gaps"],[])
    def test_empty(self):
        _,x=run(10,8,[]);self.assertEqual(x["uncovered_seconds"],"5/4")
    def test_one_frame(self):
        _,x=run(48000,48000,[("a",47999,48000)])
        self.assertEqual(x["covered_seconds"],"1/48000")
    def test_bad_range(self):
        self.assertEqual(run(4,3,[("a",1,1)])[0],2)
        self.assertEqual(run(4,3,[("a",1,5)])[0],2)
    def test_duplicate(self):
        self.assertEqual(run(4,3,[("a",0,1),("a",2,3)])[0],2)
    def test_invalid_type(self):
        self.assertEqual(run(True,3,[])[0],2)
        self.assertEqual(run(4,3,[("a",False,1)])[0],2)
    def test_zero_rate(self):
        self.assertEqual(run(4,0,[])[0],2)
if __name__=="__main__":unittest.main()
