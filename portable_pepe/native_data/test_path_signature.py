import unittest,random
from fractions import Fraction as F
from path_signature import evaluate
class T(unittest.TestCase):
 def test_reference(self):
  rng=random.Random(505)
  for n in range(256):
   P=[[F(rng.randint(-10,10),rng.randint(1,8)) for _ in range(2)] for _ in range(rng.randint(2,20))]
   r=evaluate({"points":[list(map(str,p)) for p in P]})
   # Independent closed polygon shoelace area, closing via straight chord.
   area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(P,P[1:]+[P[0]]))/2
   dx=P[-1][0]-P[0][0];dy=P[-1][1]-P[0][1]
   expected=[[dx*dx/2,dx*dy/2+area],[dx*dy/2-area,dy*dy/2]]
   self.assertEqual(r["level1"],list(map(str,[dx,dy])))
   self.assertEqual([[F(s) for s in row] for row in r["level2"]],expected)
   self.assertEqual(F(r["signed_area"]),area)
   self.assertEqual(evaluate({"points":[[str(x+2),str(y-3)] for x,y in P]}),r)
 def test_refusal(self):
  for a in [{"points":[]},{"points":[["0","0"]]*65},{"points":[["1/0","0"],["0","0"]]},{"points":[[0,"0"],["0","0"]]},{"points":[["0"],["0","0"]]}]:
   with self.assertRaises(ValueError):evaluate(a)
