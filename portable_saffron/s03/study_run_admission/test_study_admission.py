import unittest,hashlib,json
from fractions import Fraction
from study_admission import inspect_runs
class Admission(unittest.TestCase):
 def test_distinct_states(self):
  a={"before":[{"id":"a","value":"0"},{"id":"b","value":None},{"id":"c","value":""},{"id":"d"},{"id":"e","value":"1.0000000000000001"},{"id":"f","value":"1000000001"},{"id":"g","value":"no"},{"id":"h","value":"  "},{"id":"i","value":True}],"after":[{"id":"a","value":"0.1"},{"id":"j","value":"2"}]}
  r=inspect_runs(a); m={x["id"]:x for x in r["rows"]}
  self.assertEqual([m[k]["before"]["state"] for k in "abcdefghij"],["valid","reported_null","empty","missing_value","precision_loss","out_of_range","malformed","whitespace","wrong_type","not_supplied"])
  self.assertEqual(r["summary"]["eligible_pairs"],1);self.assertEqual(r["summary"]["eligible_fraction"],"1/10")
  self.assertEqual(r["summary"]["before"]["valid"],1);self.assertEqual(r["summary"]["after"]["valid"],2)
  self.assertEqual(m["a"]["before"]["value_sha256"],hashlib.sha256(b"0").hexdigest());self.assertFalse(r["summary"]["all_ready"])
  self.assertEqual(r,inspect_runs({k:list(reversed(v)) for k,v in a.items()}))
 def test_max_and_exact_boundaries(self):
  rows=[{"id":f"R{i:03}","value":"-1e9" if i%2 else "0.000000000000000001"} for i in range(500)]
  b=[{"id":x["id"],"value":"1e9"} for x in rows]
  r=inspect_runs({"before":rows,"after":b});self.assertEqual(r["summary"]["eligible_fraction"],"1");self.assertTrue(r["summary"]["all_ready"]);self.assertEqual(len(r["rows"]),500)
  r=inspect_runs({"before":rows,"after":[{"id":f"S{i:03}","value":"0"} for i in range(500)]});self.assertEqual(r["summary"]["union_ids"],1000);self.assertEqual(r["summary"]["eligible_fraction"],"0")
  self.assertIsNone(inspect_runs({"before":[],"after":[]})["summary"]["eligible_fraction"])
  self.assertFalse(inspect_runs({"before":[{"id":"a","value":"1"}],"after":[{"id":"a","value":"1"}]})["summary"]["all_ready"])
 def test_refusals(self):
  for bad in [None,{"before":[]},{"before":[{"id":"x"},{"id":"x","value":"0"}],"after":[]},{"before":[{"id":" x"}],"after":[]},{"before":[{"id":"a","value":"1","extra":0}],"after":[]},{"before":[{"id":f"x{i}"} for i in range(501)],"after":[]}]:
   with self.subTest(bad=type(bad)),self.assertRaises(ValueError):inspect_runs(bad)
if __name__=="__main__":unittest.main()
