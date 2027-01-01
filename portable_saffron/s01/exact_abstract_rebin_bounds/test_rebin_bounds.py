import unittest
from rebin_bounds import evaluate,load
def d(a,b,m):return dict(source_edges=a,target_edges=b,mass=m)
class Rebin(unittest.TestCase):
    def test_split(self):
        r=evaluate(d(["0","2"],["0","1","2"],["5"]));self.assertEqual([(x["lower"],x["upper"],x["exact"]) for x in r["target_bins"]],[("0","5",None),("0","5",None)]);self.assertEqual(r["total_mass"],"5")
    def test_coarse(self):
        r=evaluate(d(["0","1","2"],["0","2"],["1/3","2/3"]));self.assertEqual(r["target_bins"][0]["exact"],"1")
    def test_misaligned(self):
        r=evaluate(d(["0","1","3","4"],["0","2","4"],["1","2","3"]));self.assertEqual([(x["lower"],x["upper"]) for x in r["target_bins"]],[("1","3"),("3","5")])
    def test_zero_and_tiny(self):
        r=evaluate(d(["100000000000","100000000000.000000000001","100000000001"],["100000000000","100000000001"],["0","1"]));self.assertEqual(r["target_bins"][0]["exact"],"1")
        r=evaluate(d(["0","2"],["0","1","2"],["0"]));self.assertTrue(r["all_exact"])
    def test_max(self):
        a=list(map(str,range(33)));r=evaluate(d(a,a,["1"]*32));self.assertEqual(len(r["target_bins"]),32);self.assertTrue(r["all_exact"])
    def test_refuse(self):
        for z in ({},d(["0","1"],["0","2"],["1"]),d(["0","0"],["0","1"],["1"]),d(["0","1"],["0","1"],["-1"]),d(["0","1"],["0","1"],[]),d(list(map(str,range(34))),["0","33"],["1"]*33)):
            with self.assertRaises(ValueError):evaluate(z)
        with self.assertRaises(ValueError):load('{"mass":[],"mass":[]}')
if __name__=="__main__":unittest.main()
