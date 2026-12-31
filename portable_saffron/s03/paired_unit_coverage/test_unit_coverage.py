import unittest
from unit_coverage import inspect_pairs
def q(v,u):return {"value":v,"unit":u}
class TestCoverage(unittest.TestCase):
 def test_partial(self):
  a={"dimension":"temperature_absolute","pairs":[{"id":"a","before":q("32","degF"),"after":q("33","degF")},{"id":"b","before":q("0","degC"),"after":q("273.15","K")},{"id":"c","before":q("0","degC")},{"id":"d","before":None,"after":q("1","K")},{"id":"e","before":{"value":"1"},"after":q("1","K")},{"id":"f","before":q("0","dC"),"after":q("1","K")}]}
  r=inspect_pairs(a);s=r["summary"];m={x["id"]:x for x in r["rows"]}
  self.assertEqual(s["comparable_fraction"],"1/3");self.assertEqual(s["decimal_eligible_fraction"],"1/6");self.assertEqual(s["delta_sum_exact"],"5/9");self.assertEqual(s["mean_delta_exact"],"5/18")
  self.assertEqual([m[k]["pair_state"] for k in "abcdef"],["exact_only","decimal_eligible","incomplete","incomplete","incomplete","invalid"])
  self.assertEqual([m[k]["before_state"] for k in "def"],["reported_null","missing_field","invalid"])
  self.assertEqual(r,inspect_pairs(dict(a,pairs=list(reversed(a["pairs"])))))
 def test_max_empty(self):
  rows=[{"id":f"R{i:03}","before":q("1","in"),"after":q("25.4","mm")} for i in range(500)]
  r=inspect_pairs({"dimension":"length","pairs":rows});self.assertEqual(r["summary"]["comparable_fraction"],"1");self.assertEqual(r["summary"]["delta_sum_exact"],"0")
  r=inspect_pairs({"dimension":"length","pairs":[]});self.assertIsNone(r["summary"]["comparable_fraction"]);self.assertIsNone(r["summary"]["delta_sum_exact"])
 def test_refuse(self):
  for a in [None,{"dimension":"bad","pairs":[]},{"dimension":"length","pairs":[{"id":"x"},{"id":"x"}]},{"dimension":"length","pairs":[{"id":" x"}]},{"dimension":"length","pairs":[{"id":"x","extra":True}]},{"dimension":"length","pairs":[{"id":f"x{i}"} for i in range(501)]}]:
   with self.assertRaises(ValueError):inspect_pairs(a)
if __name__=="__main__":unittest.main()
