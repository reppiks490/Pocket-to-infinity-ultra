import unittest,random,json
from grid_coordinates import evaluate
class Test(unittest.TestCase):
 def test_roundtrip(self):
  rng=random.Random(404);pool=[None,False,True,0,1,-1,"","0","é","é","雪","=1+1","\n"]
  for _ in range(256):
   r,c=rng.randrange(10),rng.randrange(10);g=[[rng.choice(pool) for j in range(c)] for i in range(r)]
   a=evaluate({"mode":"long","rows":r,"columns":c,"grid":g});rng.shuffle(a["cells"])
   b=evaluate({"mode":"wide","rows":r,"columns":c,"cells":a["cells"]})
   self.assertEqual(json.dumps(b["grid"],ensure_ascii=False),json.dumps(g,ensure_ascii=False))
 def test_refusal(self):
  for a in [{"mode":"long","rows":1,"columns":2,"grid":[[1]]},{"mode":"long","rows":1,"columns":1,"grid":[[1.0]]},{"mode":"wide","rows":1,"columns":2,"cells":[{"row":0,"column":0,"value":0}]*2},{"mode":"wide","rows":1,"columns":1,"cells":[]},{"mode":"wide","rows":1,"columns":1,"cells":[{"row":True,"column":0,"value":0}]},{"mode":"long","rows":1,"columns":1,"grid":[[2**53]]}]:
   with self.assertRaises(ValueError):evaluate(a)
