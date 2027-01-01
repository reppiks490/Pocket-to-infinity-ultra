import unittest
from sparse_rebin import sparse
def d(a,b,m):return dict(source_edges=a,target_edges=b,mass=m,places=2,mode="half_even")
class Sparse(unittest.TestCase):
    def test_unbounded(self):
        r=sparse(d(["0","1","3","4"],["0","2","4"],[{"value":"1"},{},{"value":"3"}]));self.assertIsNone(r["total_mass"]);self.assertEqual(r["known_total_mass"],"4");self.assertEqual([(x["lower"],x["upper"],x["known_upper"]) for x in r["target_bins"]],[("1",None,"1"),("3",None,"3")]);self.assertTrue(all(x["display"]["certified_nearest"] is None for x in r["target_bins"]))
    def test_local(self):
        r=sparse(d(["0","1","2"],["0","1","2"],[{},{"value":"0"}]));self.assertIsNone(r["target_bins"][0]["upper"]);self.assertEqual(r["target_bins"][1]["exact"],"0")
    def test_states(self):
        r=sparse(d(list(map(str,range(6))),["0","5"],[{},{"value":None},{"value":" "},{"value":False},{"value":"0"}]));self.assertEqual(r["counts"],dict(absent=1,null=1,blank=1,invalid=1,observed=1));self.assertIsNone(r["total_mass"])
    def test_max(self):
        a=list(map(str,range(33)));r=sparse(d(a,a,[{"value":"1"}]*32));self.assertTrue(r["all_exact"]);self.assertEqual(r["total_mass"],"32")
    def test_refuse(self):
        for z in (d(["0","1"],["0","2"],[{}]),d(["0","1"],["0","1"],[]),d(["0","1"],["0","1"],[{"bad":1}]),{**d(["0","1"],["0","1"],[{}]),"places":True},{**d(["0","1"],["0","1"],[{}]),"mode":"floor"}):
            with self.assertRaises(ValueError):sparse(z)
if __name__=="__main__":unittest.main()
