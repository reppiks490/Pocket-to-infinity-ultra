import unittest
from fractions import Fraction as F
from edges import evaluate
class Test(unittest.TestCase):
 def test_equal(self):
  x=evaluate({"lower":"-1","upper":"1","bins":3,"places":1})
  self.assertEqual(x["edges"],["-1","-1/3","1/3","1"]);self.assertEqual(x["display"],["-1.0","-0.3","0.3","1.0"]);self.assertFalse(x["display_collisions"])
 def test_collision(self):
  x=evaluate({"lower":"0","upper":"1/1000","bins":4,"places":2});self.assertEqual(len(x["edges"]),5);self.assertEqual(x["display_collisions"],[1,2,3,4])
 def test_bound(self):
  x=evaluate({"lower":"1000000000000000000000000000","upper":"1000000000000000000000000001","bins":64,"places":32})
  a=list(map(F,x["edges"]));self.assertEqual(len(a),65);self.assertTrue(all(b-a==F(1,64) for a,b in zip(a,a[1:])))
 def test_signed_ties(self):
  x=evaluate({"lower":"-1/2","upper":"1/2","bins":2,"places":0});self.assertEqual(x["display"],["0","0","0"]);self.assertEqual(x["display_collisions"],[1,2])
 def test_refusal(self):
  for o in [{"lower":"0","upper":"0","bins":1,"places":0},{"lower":"1","upper":"0","bins":1,"places":0},{"lower":"0","upper":"1","bins":True,"places":0},{"lower":"0","upper":"1","bins":65,"places":0},{"lower":"0","upper":"1","bins":1,"places":33}]:
   with self.assertRaises(ValueError):evaluate(o)
if __name__=="__main__":unittest.main()
