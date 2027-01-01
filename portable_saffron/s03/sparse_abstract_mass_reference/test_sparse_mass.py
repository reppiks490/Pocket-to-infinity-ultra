import unittest,json
from pathlib import Path
from sparse_mass import sparse
def t(v):return dict(rows=["a","b"],columns=["x","y"],values=v,places=2,mode="half_even")
class Sparse(unittest.TestCase):
    def test_states(self):
        r=sparse(json.loads(Path("example.json").read_text()))
        self.assertEqual(r["counts"],{"absent":1,"null":1,"blank":1,"invalid":1,"observed":5})
        self.assertEqual(r["reference_status"],"unavailable_incomplete");self.assertIsNone(r["full_total"])
        self.assertEqual(r["records"][0]["mass"],"0")
        self.assertIsNone(r["row_coverage"][0]["full_total"]);self.assertEqual(r["row_coverage"][0]["known_subtotal"],"0")
    def test_full(self):
        r=sparse(t({"a":{"x":"1","y":"0"},"b":{"x":"0","y":"1"}}))
        self.assertEqual(r["reference_status"],"defined");self.assertEqual(r["normalized_half_l1"],"1/2")
    def test_zero(self):
        r=sparse(t({"a":{"x":"0","y":"0"},"b":{"x":"0","y":"0"}}))
        self.assertEqual(r["reference_status"],"undefined_zero_total");self.assertEqual(r["full_total"],"0")
        self.assertIsNone(sparse(t({}))["known_subtotal"])
    def test_max(self):
        ids=[str(i) for i in range(8)]
        r=sparse(dict(rows=ids,columns=ids,values={i:{j:"1" for j in ids} for i in ids},places=2,mode="half_even"))
        self.assertEqual((r["observed"],r["full_total"],r["reference_status"]),(64,"64","defined"))
    def test_refuse(self):
        for v in ({"bad":{}},{"a":{"bad":"1"}},{"a":None},[]):
            with self.assertRaises(ValueError):sparse(t(v))
        with self.assertRaises(ValueError):sparse(t({})|{"places":True})
if __name__=="__main__":unittest.main()
