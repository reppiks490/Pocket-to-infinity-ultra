import unittest
from fractions import Fraction as F
from interval_bounds import evaluate
def calc(op,a,b):return evaluate({"op":op,"left":[str(x) for x in a],"right":[str(x) for x in b]})
class Tests(unittest.TestCase):
 def test_add_sub(self):
  self.assertEqual(calc("add",(-2,3),(4,5))["bounds"],["2","8"])
  self.assertEqual(calc("subtract",(-2,3),(4,5))["bounds"],["-7","-1"])
 def test_signed(self):
  self.assertEqual(calc("multiply",(-2,3),(-4,5))["bounds"],["-12","15"])
  self.assertEqual(calc("divide",(-2,3),(-5,-4))["bounds"],["-3/4","1/2"])
 def test_zero(self):
  self.assertEqual(calc("multiply",(0,0),(-1,1))["bounds"],["0","0"])
  for b in [(-1,1),(0,3),(-3,0),(0,0)]:
   self.assertEqual(calc("divide",(0,0),b)["status"],"undefined_possible_zero")
 def test_cancellation(self):
  n=10**30
  self.assertEqual(calc("subtract",(n,n+1),(n,n+1))["bounds"],["-1","1"])
 def test_grid(self):
  for a in [(-2,3),(-5,-2),(0,2),(1,1)]:
   for b in [(-4,5),(-3,-1),(1,4),(2,2)]:
    for op,func in [("add",lambda x,y:x+y),("subtract",lambda x,y:x-y),("multiply",lambda x,y:x*y),("divide",lambda x,y:x/y)]:
     if op=="divide" and b[0]<=0<=b[1]:continue
     val=[func(F(x,2),F(y,2)) for x in range(2*a[0],2*a[1]+1) for y in range(2*b[0],2*b[1]+1)]
     self.assertEqual(calc(op,a,b)["bounds"],[str(min(val)),str(max(val))])
 def test_refuse(self):
  for a in [{"op":"power","left":["1","2"],"right":["1","2"]},{"op":"add","left":["2","1"],"right":["1","2"]},{"op":"add","left":[1,2],"right":["1","2"]},{"op":"add","left":["1/0","2"],"right":["1","2"]},{"op":"add","left":["1e5","2"],"right":["1","2"]}]:
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
