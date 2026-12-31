import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("norm_diagnostic.py")
def run(values,tolerance="1e-12"):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"values":values,"relative_squared_tolerance":tolerance}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class Norm(unittest.TestCase):
    def test_pythagorean(self):
        rc,x=run(["3","4"],"0");self.assertEqual(rc,0)
        self.assertEqual(x["exact_squared_norm"],"25")
        self.assertEqual(x["stable"]["value"],5)
        self.assertTrue(x["stable"]["within_tolerance"])
    def test_overflow_naive(self):
        _,x=run(["1e200","1e200"])
        self.assertIsNone(x["naive"]["value"])
        self.assertFalse(x["naive"]["within_tolerance"])
        self.assertTrue(x["stable"]["within_tolerance"])
    def test_underflow_naive(self):
        _,x=run(["1e-200","1e-200"])
        self.assertEqual(x["naive"]["value"],0)
        self.assertFalse(x["naive"]["within_tolerance"])
        self.assertTrue(x["stable"]["within_tolerance"])
    def test_zero(self):
        _,x=run(["0","-0"],"0")
        self.assertEqual(x["stable"]["relative_squared_error"],"0")
        self.assertTrue(x["naive"]["within_tolerance"])
    def test_sign_permutation(self):
        _,a=run(["3","-4"])
        _,b=run(["4","-3"])
        self.assertEqual(a["stable"],b["stable"])
    def test_invalid(self):
        self.assertEqual(run(["NaN"])[0],2)
        self.assertEqual(run(["1e999"])[0],2)
        self.assertEqual(run(["1"],"-1")[0],2)
    def test_limits(self):
        self.assertEqual(run([])[0],2);self.assertEqual(run(["1"]*33)[0],2)
    def test_tolerance_control(self):
        _,x=run(["1","1"],"0")
        self.assertFalse(x["stable"]["within_tolerance"])
if __name__=="__main__":unittest.main()
