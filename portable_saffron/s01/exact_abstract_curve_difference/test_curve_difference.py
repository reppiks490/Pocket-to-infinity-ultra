import unittest
from curve_difference import evaluate,load
def c(a,b):return {"left":[list(map(str,x)) for x in a],"right":[list(map(str,x)) for x in b]}
class Difference(unittest.TestCase):
    def test_cross(self):
        r=evaluate(c([(0,-1),(2,1)],[(0,0),(2,0)]))
        self.assertEqual((r["signed_area"],r["absolute_area"],r["mean_absolute_difference"]),("0","1","1/2"))
        self.assertEqual(r["segments"][0]["interior_crossing"],"1")
    def test_mixed_knots(self):
        r=evaluate(c([(0,0),(3,3)],[(1,2),(2,2),(4,2)]))
        self.assertEqual(r["compared_length"],"2");self.assertEqual(r["signed_area"],"0");self.assertEqual(r["absolute_area"],"1")
    def test_touch_disjoint(self):
        r=evaluate(c([(0,1),(1,2)],[(1,3),(2,4)]))
        self.assertEqual(r["overlap_status"],"point_only");self.assertEqual(r["point"],{"x":"1","difference":"-1"});self.assertIsNone(r["absolute_area"])
        r=evaluate(c([(0,0),(1,0)],[(2,0),(3,0)]));self.assertEqual(r["overlap_status"],"disjoint")
    def test_swap(self):
        a=[(0,0),(1,1)];b=[(0,2),(1,2)];x=evaluate(c(a,b));y=evaluate(c(b,a))
        self.assertEqual((x["signed_area"],y["signed_area"],x["absolute_area"]),("-3/2","3/2","3/2"))
    def test_max(self):
        a=[(2*i,1) for i in range(32)];b=[(2*i+1,0) for i in range(32)]
        x=evaluate(c(a,b));self.assertEqual(len(x["segments"]),61);self.assertEqual(x["absolute_area"],"61")
    def test_refuse(self):
        for d in ({},c([(0,1),(0,2)],[(0,1),(1,2)]),c([(0,1)],[(0,1),(1,2)]),c([(0,"1/0"),(1,0)],[(0,0),(1,0)]),c([(i,0) for i in range(33)],[(0,1),(1,2)])):
            with self.assertRaises(ValueError):evaluate(d)
        with self.assertRaises(ValueError):load('{"left":[],"left":[]}')
if __name__=="__main__":unittest.main()
