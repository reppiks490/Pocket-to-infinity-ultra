import unittest,json
from sparse_rank import sparse
class Sparse(unittest.TestCase):
    def test_missing(self):
        with open("example.json") as f:r=sparse(json.load(f))
        self.assertEqual(r["counts"],{"absent":1,"null":1,"blank":1,"invalid":1,"observed":3})
        self.assertTrue(all(x["full_declared"] is None for x in r["rows"]))
        self.assertEqual(r["rows"][4]["observed_subset"]["rank_min"],1)
    def test_full(self):
        r=sparse({"declared":["a","b"],"items":{"a":["0","0"],"b":["1","1"]},"places":2,"mode":"half_up"})
        self.assertTrue(r["complete"]);self.assertEqual(r["rows"][1]["full_declared"]["rank_min"],2)
    def test_no_data(self):
        r=sparse({"declared":["a"],"items":{},"places":2,"mode":"half_up"})
        self.assertIsNone(r["rows"][0]["observed_subset"]);self.assertFalse(r["complete"])
    def test_max(self):
        ids=[f"x{i:02}" for i in range(64)]
        r=sparse({"declared":ids,"items":{k:["0","1"] for k in ids},"places":2,"mode":"half_even"})
        self.assertEqual(r["observed_count"],64)
        self.assertTrue(all((x["full_declared"]["rank_min"],x["full_declared"]["rank_max"])==(1,64) for x in r["rows"]))
    def test_reject(self):
        base={"declared":["a"],"items":{},"places":2,"mode":"half_up"}
        for d in [{"declared":["a","a"]},{"declared":[]},{"items":{"b":None}},{"places":True},{"mode":"floor"}]:
            with self.assertRaises(ValueError):sparse(base|d)
if __name__=="__main__":unittest.main()
