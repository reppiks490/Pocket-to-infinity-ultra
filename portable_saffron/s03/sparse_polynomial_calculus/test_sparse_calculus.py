import unittest
from sparse_calculus import sparse
def d(c,a,b):return dict(coefficients=c,bounds=[a,b],places=2,mode="half_even")
class Sparse(unittest.TestCase):
    def test_symmetry(self):
        r=sparse(d([{"value":"2"},{},{"value":"1"},{ "value":None}]," -1".strip(),"1"));self.assertEqual(r["signed_integral"],"14/3");self.assertIsNone(r["value_at_start"]);self.assertEqual(r["integral_terms"][1]["exact"],"0");self.assertEqual(r["integral_terms"][3]["exact"],"0")
    def test_missing_constant(self):
        r=sparse(d([{},{"value":"3"},{"value":"2"}],"0","1"));self.assertEqual(r["derivative_at_start"],"3");self.assertIsNone(r["value_at_start"]);self.assertEqual(r["functionals"]["signed_integral"]["known_subtotal"],"13/6");self.assertIsNone(r["signed_integral"])
    def test_zero(self):
        r=sparse(d([{"value":"0"},{"value":" "},{"value":False},{"value":None},{}],"0","0"));self.assertEqual(r["value_at_start"],"0");self.assertEqual(r["signed_integral"],"0");self.assertIsNone(r["derivative_at_start"]);self.assertEqual(r["counts"],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
    def test_max(self):
        r=sparse(d([{"value":"1"}]*32,"0","1"));self.assertEqual(len(r["primitive_zero_constant"]),33);self.assertEqual(r["derivative_at_end"],"496");self.assertEqual(r["functionals"]["value_at_start"]["required_nonzero_weights"],1)
    def test_refuse(self):
        for v in (d([],"0","1"),d([{}]*33,"0","1"),d([{"bad":1}],"0","1"),d([{}],"x","1"),{**d([{}],"0","1"),"places":19}):
            with self.assertRaises(ValueError):sparse(v)
if __name__=="__main__":unittest.main()
