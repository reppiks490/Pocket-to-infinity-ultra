import unittest
from polynomial_calculus import evaluate,load
def d(c,a,b):return dict(coefficients=c,bounds=[a,b])
class Calculus(unittest.TestCase):
    def test_exact(self):
        r=evaluate(d(["1","2","3"],"0","2"));self.assertEqual(r["derivative"],["2","6"]);self.assertEqual(r["primitive_zero_constant"],["0","1","1","1"]);self.assertEqual(r["signed_integral"],"14");self.assertEqual(r["derivative_at_end"],"14")
    def test_oriented(self):
        r=evaluate(d(["0","1"],"2","-2"));self.assertEqual(r["signed_integral"],"0")
        self.assertEqual(evaluate(d(["1"],"2","-1"))["signed_integral"],"-3")
    def test_constant(self):
        x=evaluate(d(["7/3"],"1/2","1/2"));self.assertEqual(x["derivative"],["0"]);self.assertEqual(x["signed_integral"],"0");self.assertEqual(x["value_at_end"],"7/3")
    def test_cancel(self):
        r=evaluate(d(["-100000000000","1"],"100000000000","100000000000.000000000001"));self.assertEqual(r["signed_integral"],"1/2000000000000000000000000");self.assertEqual(r["value_at_end"],"1/1000000000000")
    def test_max(self):
        r=evaluate(d(["1"]*32,"0","1"));self.assertEqual(len(r["derivative"]),31);self.assertEqual(len(r["primitive_zero_constant"]),33);self.assertEqual(r["derivative_at_end"],"496")
    def test_refuse(self):
        for x in ({},d([],"0","1"),d(["1"]*33,"0","1"),d(["1/0"],"0","1"),d([True],"0","1"),d(["1"],"x","1")):
            with self.assertRaises(ValueError):evaluate(x)
        with self.assertRaises(ValueError):load('{"coefficients":[],"coefficients":[]}')
if __name__=="__main__":unittest.main()
