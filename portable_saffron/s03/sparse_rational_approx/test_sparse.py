import unittest
from sparse import evaluate
def obj(items):return {"items":items,"max_denominator":3,"tolerance":"1/100"}
class Tests(unittest.TestCase):
    def test_types(self):
        r=evaluate(obj([{"id":"a"},{"id":"b","value":None},{"id":"c","value":" "},{"id":"d","value":False},{"id":"e","value":"0"},{"id":"f","value":"3/7"}]))
        self.assertEqual(r["counts"],{"absent":1,"null":1,"blank":1,"invalid":1,"observed":2})
        self.assertEqual(r["feasible"],1);self.assertEqual(r["infeasible"],1)
        self.assertEqual(r["items"][4]["approx"]["nearest"],"0")
        self.assertEqual(r["items"][5]["tolerance"]["status"],"infeasible")
        self.assertIsNone(r["items"][0]["approx"])
    def test_missing(self):
        r=evaluate(obj([{"id":"a"},{"id":"b","value":None}]))
        self.assertEqual(r["observed"],0);self.assertIsNone(r["observed_fraction_feasible"])
    def test_full(self):
        r=evaluate(obj([{"id":str(i),"value":"1/3"} for i in range(64)]))
        self.assertEqual(r["observed_fraction_feasible"],"1");self.assertEqual(r["observed"],64)
    def test_bad(self):
        for x in [obj([]),obj([{"id":"a"},{"id":"a"}]),obj([{"id":"!","value":"1"}]),obj([{"id":"a","extra":0}]),{**obj([{"id":"a"}]),"tolerance":"-1"}, {**obj([{"id":"a"}]),"max_denominator":True}]:
            with self.assertRaises(ValueError):evaluate(x)
if __name__=="__main__":unittest.main()
