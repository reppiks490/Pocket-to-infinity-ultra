import unittest
from fractions import Fraction as F
from mass_reference import evaluate,load
def table(m):return {"rows":[f"r{i}" for i in range(len(m))],"columns":[f"c{i}" for i in range(len(m[0]))],"values":[list(map(str,v)) for v in m]}
class Table(unittest.TestCase):
    def test_diagonal(self):
        r=evaluate(table([[1,0],[0,1]]));self.assertEqual(r["normalized_half_l1"],"1/2")
        self.assertEqual([x["reference"] for x in r["cells"]],["1/2"]*4)
    def test_reference_equal(self):
        r=evaluate(table([[2,4],[3,6]]));self.assertEqual(r["absolute_difference_sum"],"0")
    def test_zero(self):
        r=evaluate(table([[0,0],[0,0]]));self.assertFalse(r["reference_defined"]);self.assertIsNone(r["normalized_half_l1"])
        self.assertTrue(all(x["reference"] is None for x in r["cells"]))
    def test_marginals(self):
        r=evaluate(table([["1/3","2/7","0"],["2","0","3/5"]]))
        for key,v in r["row_totals"].items():self.assertEqual(sum(F(x["reference"]) for x in r["cells"] if x["row"]==key),F(v))
        for key,v in r["column_totals"].items():self.assertEqual(sum(F(x["reference"]) for x in r["cells"] if x["column"]==key),F(v))
        self.assertEqual(sum(F(x["difference"]) for x in r["cells"]),0)
    def test_max(self):
        r=evaluate(table([[1]*8 for _ in range(8)]));self.assertEqual(len(r["cells"]),64);self.assertEqual(r["total"],"64");self.assertEqual(r["normalized_half_l1"],"0")
    def test_refuse(self):
        for v in [{},table([[-1]]),table([["1/0"]]),table([[True]]),table([[1,2],[3]]),{"rows":["a","a"],"columns":["b"],"values":[["1"],["1"]]},table([[1]*9])]:
            with self.assertRaises(ValueError):evaluate(v)
        with self.assertRaises(ValueError):load('{"rows":[],"rows":[]}')
if __name__=="__main__":unittest.main()
