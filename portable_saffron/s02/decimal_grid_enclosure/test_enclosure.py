import unittest
from fractions import Fraction as F
from enclosure import evaluate
def run(a,b,p):return evaluate({"bounds":[str(a),str(b)],"places":p})
class Tests(unittest.TestCase):
 def test_signed(self):
  x=run("-1/3","2/3",2);self.assertEqual(x["outer"],["-0.34","0.67"]);self.assertEqual(x["inner"],["-0.33","0.66"]);self.assertEqual(x["grid_points"],100)
 def test_empty(self):
  x=run("1/1001","1/1000",2);self.assertEqual(x["outer"],["0.00","0.01"]);self.assertIsNone(x["inner"]);self.assertEqual(x["grid_points"],0)
 def test_exact(self):
  x=run("-0.00","0",3);self.assertEqual(x["outer"],["0.000","0.000"]);self.assertEqual(x["inner"],x["outer"]);self.assertEqual(x["grid_points"],1)
 def test_oracle(self):
  for n in range(-7,8):
   for d in range(1,6):
    a=F(n,d);b=a+F(1,7)
    for p in (0,1,2):
     r=run(a,b,p);lo,hi=map(F,r["outer"]);q=F(1,10**p)
     self.assertTrue(lo<=a<=b<=hi);self.assertTrue(lo+q>a and hi-q<b)
     c=[F(i,10**p) for i in range(int(lo*10**p),int(hi*10**p)+1) if a<=F(i,10**p)<=b]
     self.assertEqual(r["grid_points"],len(c));self.assertEqual(None if r["inner"] is None else list(map(F,r["inner"])),None if not c else [c[0],c[-1]])
 def test_refuse(self):
  for a in [{"bounds":["2","1"],"places":0},{"bounds":["0","1"],"places":True},{"bounds":["0","1"],"places":33},{"bounds":["0","NaN"],"places":0},{"bounds":[0,1],"places":0}]:
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
