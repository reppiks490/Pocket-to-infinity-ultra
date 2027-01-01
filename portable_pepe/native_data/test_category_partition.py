import unittest
from fractions import Fraction as F
from category_partition import evaluate,load
def r(a,b,k):return dict(start=str(a),end=str(b),label=k)
def d(a,b,lo="0",hi="6"):return dict(domain=[lo,hi],left=a,right=b)
class Partition(unittest.TestCase):
    def test_five(self):
        x=evaluate(d([r(0,2,"a"),r(2,3,"b"),r(4,5,"c")],[r(1,3,"a"),r(3,4,"b")]))
        self.assertEqual([v["length"] for v in x["categories"]],["1","1","2","1","1"]);self.assertEqual(x["match_fraction_given_joint"],"1/2")
    def test_empty(self):
        x=evaluate(d([],[]));self.assertEqual(x["categories"][-1]["length"],"6");self.assertIsNone(x["match_fraction_given_joint"])
    def test_touch(self):
        x=evaluate(d([r(0,1,"a"),r(1,2,"b")],[r(1,2,"a")]))
        self.assertEqual(x["segments"][0]["category"],"left_only");self.assertEqual(x["segments"][1]["category"],"both_differ")
    def test_exact_tiny(self):
        x=evaluate(d([r("100000000000","100000000000.000000000001","a")],[],"100000000000","100000000001"))
        self.assertEqual(x["categories"][2]["length"],"1/1000000000000")
    def test_max(self):
        a=[r(4*i+1,4*i+2,"a") for i in range(32)];b=[r(4*i+3,4*i+4,"b") for i in range(32)]
        x=evaluate(d(a,b,"0","129"));self.assertEqual(len(x["segments"]),129);self.assertEqual([v["length"] for v in x["categories"]],["0","0","32","32","65"])
    def test_refuse(self):
        for z in (d([r(0,2,"a"),r(1,3,"b")],[]),d([r(0,7,"a")],[]),d([r(1,1,"a")],[]),d([r(0,1,"")],[]),d([],[],"1","0"),d([r(i,i+1,"a") for i in range(33)],[],"0","40")):
            with self.assertRaises(ValueError):evaluate(z)
        with self.assertRaises(ValueError):load('{"domain":[],"domain":[]}')
if __name__=="__main__":unittest.main()
