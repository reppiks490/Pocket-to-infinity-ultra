import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("rgba_audit.py")
def run(w,h,pixels):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"width":w,"height":h,"pixels":pixels}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class RGBA(unittest.TestCase):
    def test_partial_and_opaque(self):
        rc,r=run(3,2,["#00000000","#FF000080","#00000000","#00000000","#0000FFFF","#00000000"])
        self.assertEqual(rc,0)
        self.assertEqual(r["alpha_counts"],{"transparent":4,"partial":1,"opaque":1})
        self.assertEqual(r["visible_bounds"],[1,0,2,2])
        self.assertEqual(r["opaque_bounds"],[1,1,2,2])
        self.assertEqual(r["aspect_ratio"],"3/2")
    def test_transparent_rgb_preserved(self):
        _,r=run(2,1,["#FF000000","#0000FF00"])
        self.assertIsNone(r["visible_bounds"]);self.assertEqual(len(r["palette"]),2)
        self.assertIsNone(r["opaque_bounds"])
    def test_case_canonical(self):
        _,r=run(2,1,["#ffffffFF","#FFFFFFFF"])
        self.assertEqual(r["palette"],[{"rgba":"#FFFFFFFF","count":2}])
    def test_opaque_full(self):
        _,r=run(1,1,["#010203FF"])
        self.assertEqual(r["visible_bounds"],[0,0,1,1]);self.assertEqual(r["opaque_bounds"],[0,0,1,1])
    def test_dimensions(self):
        self.assertEqual(run(True,1,["#000000FF"])[0],2)
        self.assertEqual(run(33,1,[])[0],2)
    def test_count(self):
        self.assertEqual(run(2,2,["#000000FF"])[0],2)
    def test_invalid_color(self):
        self.assertEqual(run(1,1,["#000000"])[0],2)
    def test_hash_identity(self):
        _,a=run(2,1,["#00000000","#FFFFFFFF"]);_,b=run(2,1,["#FFFFFFFF","#00000000"])
        self.assertNotEqual(a["rgba_bytes_sha256"],b["rgba_bytes_sha256"])
if __name__=="__main__":unittest.main()
