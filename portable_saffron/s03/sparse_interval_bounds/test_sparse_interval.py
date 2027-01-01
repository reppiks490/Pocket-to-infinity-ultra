import unittest
from sparse_interval import evaluate
def obj(items,p=2):return {"items":items,"places":p}
def row(i,l,r,op="add"):return {"id":str(i),"op":op,"left":l,"right":r}
class Test(unittest.TestCase):
 def test_states(self):
  r=evaluate(obj([{"id":"a","op":"add","right":["0","0"]},row("b",None,["0","1"]),row("c"," ",["0","1"]),row("d",False,["0","1"]),row("e",["0","0"],["0","0"]),row("f",["1","2"],["-1","1"],"divide")]))
  self.assertEqual(r["left_counts"],{"absent":1,"null":1,"blank":1,"invalid":1,"observed":2})
  self.assertEqual(r["both_observed"],2);self.assertEqual(r["bounded"],1);self.assertEqual(r["undefined"],1)
  self.assertEqual(r["items"][4]["grid"]["grid_points"],1);self.assertIsNone(r["items"][5]["grid"])
 def test_no_data(self):
  r=evaluate(obj([{"id":"a","op":"add"}]))
  self.assertEqual(r["both_observed"],0);self.assertIsNone(r["bounded_fraction_of_observed"])
 def test_max(self):
  r=evaluate(obj([row(i,["-1/3","2/3"],["1/7","1/5"],"multiply") for i in range(64)],32))
  self.assertEqual(r["bounded"],64);self.assertEqual(r["items"][0]["result"]["bounds"],["-1/15","2/15"])
 def test_refusals(self):
  for a in [obj([]),obj([{"id":"a","op":"add"}],True),obj([{"id":"a","op":"power"}]),obj([{"id":"a","op":"add"},{"id":"a","op":"add"}]),obj([{"id":"!", "op":"add"}]),obj([{"id":"a","op":"add","extra":1}])]:
   with self.assertRaises(ValueError):evaluate(a)
if __name__=="__main__":unittest.main()
