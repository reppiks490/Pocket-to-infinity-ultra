import unittest,json
from pathlib import Path
from sparse_product import sparse
from polynomial_product import evaluate
def side(v):return {"length":len(v),"values":{str(i):x for i,x in enumerate(v)}}
def obj(a,b):return {"left":a,"right":b,"places":2,"mode":"half_even"}
class Sparse(unittest.TestCase):
    def test_states(self):
        r=sparse(json.loads(Path("example.json").read_text()))
        self.assertEqual(r["left_counts"],{"absent":1,"null":1,"blank":1,"invalid":0,"observed":2})
        self.assertEqual(r["right_counts"]["invalid"],1);self.assertEqual(r["observed_terms"],4);self.assertFalse(r["complete"])
        self.assertEqual(r["coefficients"][1]["known_sum"],"0");self.assertIsNone(r["coefficients"][1]["full"])
        self.assertIsNone(r["coefficients"][0]["known_sum"])
    def test_full(self):
        a,b=["1","2","0"],["-1","3"]
        r=sparse(obj(side(a),side(b)));e=evaluate({"left":a,"right":b})
        self.assertEqual([x["full"]["exact"] for x in r["coefficients"]],e["coefficients"])
        self.assertEqual(r["full_degree"],e["degree"])
    def test_zero_guard(self):
        r=sparse(obj(side(["0"]),{"length":1,"values":{}}))
        self.assertIsNone(r["coefficients"][0]["known_sum"]);self.assertIsNone(r["coefficients"][0]["full"])
    def test_max(self):
        r=sparse(obj(side(["1"]*32),side(["1"]*32)))
        self.assertEqual((r["coefficient_count"],r["observed_terms"],r["complete_coefficient_count"]),(63,1024,63))
    def test_refuse(self):
        for a in ({"length":0,"values":{}},{"length":True,"values":{}},{"length":1,"values":{"1":"1"}},{"length":33,"values":{}}):
            with self.assertRaises(ValueError):sparse(obj(a,side(["1"])))
        with self.assertRaises(ValueError):sparse(obj(side(["1"]),side(["1"]))|{"places":99})
if __name__=="__main__":unittest.main()
