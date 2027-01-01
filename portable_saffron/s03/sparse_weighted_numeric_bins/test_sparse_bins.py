import unittest
from sparse_bins import evaluate
def cfg(items,edges=["0","1","2"]):return {"grid":{"mode":"explicit","edges":edges},"items":items}
def r(i,v,w):return {"id":str(i),"value":v,"weight":w}
class Test(unittest.TestCase):
 def test_mixed(self):
  x=evaluate(cfg([r(0,"0","1/2"),r(1,"1","3/2"),r(2,"2","0"),r(3,"-1","2"),r(4,"3",None),r(5," ",True),{"id":"6","value":"1"}]))
  self.assertEqual((x["values_observed"],x["paired_observed"],x["in_range_count"],x["in_range_weight"]), (6,4,4,"2"))
  self.assertEqual([b["count"] for b in x["bins"]],[1,3]);self.assertEqual([b["weight"] for b in x["bins"]],["1/2","3/2"])
  self.assertEqual(x["below"]["weight"],"2");self.assertEqual(x["above"]["count"],1);self.assertIsNone(x["above"]["weight"])
  self.assertEqual([b["weight_share"] for b in x["bins"]],["1/4","3/4"])
 def test_zero_and_missing(self):
  x=evaluate(cfg([r(0,"0","0"),r(1,None,"1"),r(2,"1","-1")]))
  self.assertEqual(x["paired_observed"],1);self.assertEqual(x["in_range_weight"],"0");self.assertIsNone(x["bins"][0]["weight_share"]);self.assertEqual(x["bins"][0]["weight"],"0");self.assertIsNone(x["bins"][1]["weight"])
 def test_uniform(self):
  x=evaluate({"grid":{"mode":"uniform","lower":"0","upper":"1/1000","bins":64,"places":1},"items":[r(i,str(i)+"/64000","1") for i in range(64)]})
  self.assertEqual([b["count"] for b in x["bins"]],[1]*64);self.assertEqual(len(x["grid"]["display_collisions"]),64)
 def test_refusal(self):
  for x in (cfg([]),cfg([r(0,"0","1"),r(0,"1","1")]),cfg([r("!","0","1")]),cfg([r(0,"0","1")],["0","0"]),{"grid":{"mode":"other"},"items":[r(0,"0","1")]}):
   with self.assertRaises(ValueError):evaluate(x)
if __name__=="__main__":unittest.main()
