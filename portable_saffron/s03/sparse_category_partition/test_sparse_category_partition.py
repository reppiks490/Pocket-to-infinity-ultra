import unittest
from fractions import Fraction as F
from sparse_category_partition import sparse
def r(a,b,*v):
    x={"start":str(a),"end":str(b)}
    if v:x["label"]=v[0]
    return x
def d(a,b,lo="0",hi="7"):return dict(domain=[lo,hi],left=a,right=b,places=2,mode="half_even")
class Sparse(unittest.TestCase):
    def test_states(self):
        z=sparse(d([r(0,1,"a"),r(1,2),r(2,3,None),r(3,4," "),r(4,5,False),r(5,6,"a")],[r(0,7,"a")]))
        self.assertEqual(z["state_lengths"]["left"],{"uncovered":"1","absent":"1","null":"1","blank":"1","invalid":"1","observed":"2"})
        self.assertEqual([v["length"] for v in z["categories"]],["2","0","0","5","0"]);self.assertEqual(z["display"]["total_display"],"7.00")
    def test_unknown_not_match(self):
        z=sparse(d([r(0,7,None)],[r(0,7,None)]));self.assertEqual(z["categories"][-1]["length"],"7");self.assertIsNone(z["match_fraction_given_joint"])
    def test_exact_refused_display(self):
        z=sparse(d([r("100000000000","100000000000.000000000001","a")],[],"100000000000","100000000001"))
        self.assertEqual(z["categories"][2]["length"],"1/1000000000000");self.assertIsNone(z["display"]);self.assertEqual(z["display_status"],"refused_exact_length_outside_display_input_bound")
    def test_max(self):
        z=sparse(d([r(4*i+1,4*i+2,"a") for i in range(32)],[r(4*i+3,4*i+4,"b") for i in range(32)],"0","129"))
        self.assertEqual(len(z["segments"]),129);self.assertEqual(sum(F(x["length"]) for x in z["categories"]),129)
    def test_refuse(self):
        for z in (d([r(0,3),r(2,5,"a")],[]),d([r(0,8)],[]),d([r(1,1)],[]),{**d([],[]),"places":True},{**d([],[]),"mode":"floor"}):
            with self.assertRaises(ValueError):sparse(z)
if __name__=="__main__":unittest.main()
