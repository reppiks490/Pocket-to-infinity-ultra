import unittest
from binning import evaluate
class Test(unittest.TestCase):
 def test_boundaries(self):
  r=evaluate({"edges":["-1","0","2"],"values":["-2","-1","0","2","3","1/2"]})
  self.assertEqual(r["assignments"],["below",0,1,1,"above",1]);self.assertEqual(r["counts"],[1,3]);self.assertEqual(r["below"],1);self.assertEqual(r["above"],1)
 def test_precision(self):
  r=evaluate({"edges":["1000000000000000000","1000000000000000000.1","1000000000000000000.2"],"values":["1000000000000000000.01","1000000000000000000.1"]});self.assertEqual(r["assignments"],[0,1])
 def test_max(self):
  r=evaluate({"edges":[str(i) for i in range(65)],"values":[str(i) for i in range(64)]});self.assertEqual(r["counts"],[1]*64)
 def test_refusal(self):
  for o in ({"edges":["0","0"],"values":["0"]},{"edges":["2","1"],"values":["1"]},{"edges":["0"],"values":["1"]},{"edges":["0","1"],"values":[False]},{"edges":["0","1"],"values":[]},{"edges":["0","1"],"values":["1/0"]}):
   with self.assertRaises(ValueError):evaluate(o)
if __name__=="__main__":unittest.main()
