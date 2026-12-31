import json,sys,subprocess,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("palette.py")
def run(obj):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps(obj).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
def example(colors=None,minimum=4.5):
    return {"colors":colors or {"black":"#000000","white":"#FFFFFF","gray":"#777777"},"pairs":[{"id":"text","foreground":"gray","background":"white","minimum":minimum},{"id":"inverse","foreground":"white","background":"black","minimum":minimum}]}
class Palette(unittest.TestCase):
    def test_reference(self):
        s,x=run(example())
        self.assertEqual(s,0)
        self.assertAlmostEqual(x["pairs"][0]["ratio"],4.478089,places=6)
        self.assertFalse(x["pairs"][0]["meets_minimum"])
        self.assertEqual(x["pairs"][1]["ratio"],21)
        self.assertTrue(x["pairs"][1]["meets_minimum"])
    def test_same_opaque(self):
        _,x=run(example({"black":"#FFFFFF","white":"#FFFFFF","gray":"#FFFFFF"},1))
        self.assertEqual([p["ratio"] for p in x["pairs"]],[1,1])
        self.assertTrue(all(p["meets_minimum"] for p in x["pairs"]))
    def test_threshold_not_rounded(self):
        _,x=run(example(minimum=4.4780895))
        self.assertFalse(x["pairs"][0]["meets_minimum"])
    def test_missing_token(self):
        self.assertEqual(run(example({"white":"#FFFFFF","black":"#000000"}))[0],2)
    def test_alpha_refused(self):
        self.assertEqual(run(example({"gray":"#77777780","white":"#FFFFFF","black":"#000000"}))[0],2)
    def test_bad_minimum(self):
        self.assertEqual(run(example(minimum=True))[0],2)
    def test_duplicate_id(self):
        x=example();x["pairs"].append(x["pairs"][0])
        self.assertEqual(run(x)[0],2)
if __name__=="__main__": unittest.main()
