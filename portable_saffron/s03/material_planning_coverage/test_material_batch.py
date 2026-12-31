import unittest
from material_batch import audit
def sample():
    items=[{"id":f"i{i}","unit":"kg" if i<6 else "m","per_batch":"2.5","pack_size":"0.3"} for i in range(8)]
    stock=[{"id":"i0","unit":"kg","available":"0"},{"id":"i1","unit":"kg","available":"0.4"},{"id":"i2","unit":"kg"},{"id":"i3","unit":"kg","available":None},{"id":"i4","unit":"kg","available":""},{"id":"i5","unit":"g","available":"1"},{"id":"i6","unit":"m","available":False}]
    return {"batches":2,"items":items,"stock":stock}
class Tests(unittest.TestCase):
    def test_mixed(self):
        a=audit(sample())
        self.assertEqual(a["summary"],{"items":8,"planned":2,"coverage":"1/4","unplanned":6,"known_packs":33,"all_items_planned":False})
        self.assertEqual([r["status"] for r in a["items"]],["planned","planned","missing_quantity","null_quantity","blank_quantity","unit_mismatch","invalid_quantity","absent_stock"])
        self.assertEqual(a["items"][0]["plan"]["packs"],17);self.assertEqual(a["items"][1]["plan"]["packs"],16)
        self.assertIsNone(a["items"][2]["plan"]);self.assertNotIn("stock",a["items"][7])
    def test_max_and_empty(self):
        a={"batches":1,"items":[{"id":f"i{i:03}","unit":"piece","per_batch":"1","pack_size":"3"} for i in range(500)],"stock":[{"id":f"i{i:03}","unit":"piece","available":"0"} for i in range(500)]}
        b=audit(a);self.assertEqual(b["summary"]["known_packs"],500);self.assertEqual(b["summary"]["coverage"],"1")
        a["items"].reverse();a["stock"].reverse();self.assertEqual(audit(a),b)
        a["items"]=[];a["stock"]=[];self.assertIsNone(audit(a)["summary"]["coverage"])
    def test_refusals(self):
        cases=[]
        a=sample();a["items"].append(a["items"][0]);cases.append(a)
        a=sample();a["stock"].append(a["stock"][0]);cases.append(a)
        a=sample();a["stock"][0]["id"]="unknown";cases.append(a)
        a=sample();a["items"][0]["pack_size"]="0";cases.append(a)
        a=sample();a["batches"]=True;cases.append(a)
        a=sample();a["stock"][0]["extra"]="x";cases.append(a)
        a=sample();a["stock"][0]["available"]=float("nan");cases.append(a)
        for a in cases:
            with self.assertRaises(ValueError):audit(a)
if __name__=="__main__":unittest.main()
