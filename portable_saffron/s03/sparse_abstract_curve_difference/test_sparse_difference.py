import unittest,json
from pathlib import Path
from sparse_difference import sparse
def kn(xs):return [{"x":str(x),"y":str(y)} for x,y in xs]
def obj(a,b):return dict(left=a,right=b,places=2,mode="half_even")
class Sparse(unittest.TestCase):
    def test_missing(self):
        r=sparse(json.loads(Path("example.json").read_text()))
        self.assertEqual(r["left_counts"],{"absent":1,"null":1,"blank":1,"invalid":1,"observed":4})
        self.assertEqual((r["declared_common_length"],r["known_compared_length"],r["uncovered_common_length"]),("7","2","5"))
        self.assertEqual(r["known_comparison"]["signed_area"],"4");self.assertIsNone(r["full_signed_area"])
    def test_overlap_complete_despite_outside_missing(self):
        r=sparse(obj([{"x":"0"},{"x":"1","y":"1"},{"x":"2","y":"2"}],kn([(1,0),(2,0)])))
        self.assertTrue(r["complete_interval"]);self.assertEqual(r["full_signed_area"],"3/2")
    def test_point(self):
        r=sparse(obj([{"x":"0"},{"x":"1","y":"1"}],kn([(1,0),(2,0)])))
        self.assertEqual(r["point"]["difference"],"1");self.assertIsNone(r["full_signed_area"])
        r=sparse(obj([{"x":"0","y":"0"},{"x":"1"}],kn([(1,0),(2,0)])));self.assertIsNone(r["point"])
    def test_max(self):
        r=sparse(obj(kn([(2*i,1) for i in range(32)]),kn([(2*i+1,0) for i in range(32)])))
        self.assertEqual(len(r["known_comparison"]["segments"]),61);self.assertTrue(r["complete_interval"])
    def test_refuse(self):
        bad=[[],[{"y":"0"},{"x":"1"}],[{"x":"2"},{"x":"1"}],[{"x":True},{"x":"1"}],[{"x":"0","z":"1"},{"x":"1"}]]
        for a in bad:
            with self.assertRaises(ValueError):sparse(obj(a,kn([(0,0),(1,1)])))
if __name__=="__main__":unittest.main()
