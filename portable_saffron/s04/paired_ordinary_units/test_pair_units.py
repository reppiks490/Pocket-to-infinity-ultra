import unittest
from pair_units import compare
def a(d,b,bu,c,cu):return {"dimension":d,"before":{"value":b,"unit":bu},"after":{"value":c,"unit":cu}}
class Units(unittest.TestCase):
 def test_exact(self):
  for x,base,b,c,delta in [(a("length","1","in","25.4","mm"),"m","127/5000","127/5000","0"),(a("mass","1000","g","2","kg"),"kg","1","2","1"),(a("duration","1","h","90","min"),"s","3600","5400","1800"),(a("temperature_absolute","32","degF","0","degC"),"K","5463/20","5463/20","0"),(a("temperature_difference","0","dC","1","dF"),"dK","0","5/9","5/9")]:
   r=compare(x);self.assertEqual((r["base_unit"],r["before_exact"],r["after_exact"],r["delta_exact"]),(base,b,c,delta))
   inv=compare(dict(x,before=x["after"],after=x["before"]));from fractions import Fraction;self.assertEqual(Fraction(inv["delta_exact"]),-Fraction(delta))
 def test_bridge(self):
  r=compare(a("length","1","in","25.4","mm"));self.assertEqual(r["before_decimal"],"0.0254");self.assertTrue(r["decimal_pair_eligible"])
  r=compare(a("temperature_difference","0","dC","1","dF"));self.assertIsNone(r["after_decimal"]);self.assertFalse(r["decimal_pair_eligible"])
  r=compare(a("length","1.0000000000000001","m","0","m"));self.assertEqual(r["before_decimal"],"1.0000000000000001");self.assertFalse(r["decimal_pair_eligible"])
  r=compare(a("duration","1000000001","s","0","s"));self.assertFalse(r["decimal_pair_eligible"])
 def test_refuse(self):
  for x in [a("length","1","kg","1","m"),a("temperature_absolute","-1","K","0","degC"),a("temperature_difference","1","degF","1","dF"),a("length","nan","m","1","m"),a("length","1e3","m","1","m"),a("length","1","M","1","m"),a("length",True,"m","1","m")]:
   with self.assertRaises(ValueError):compare(x)
if __name__=="__main__":unittest.main()
