import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("sum_diagnostic.py")
def run(values,tolerance="0"):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"values":values,"tolerance":tolerance}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class SumDiagnostic(unittest.TestCase):
    def test_cancellation(self):
        rc,x=run(["10000000000000000","1","-10000000000000000"])
        self.assertEqual(rc,0)
        self.assertEqual(x["exact_sum"],"1")
        self.assertEqual(x["naive"]["value"],0)
        self.assertFalse(x["naive"]["within_tolerance"])
        self.assertEqual(x["compensated"]["value"],1)
        self.assertTrue(x["compensated"]["within_tolerance"])
    def test_decimal_representation(self):
        _,x=run(["0.1","0.2"],"0.000000000001")
        self.assertEqual(x["exact_sum"],"3/10")
        self.assertTrue(x["compensated"]["within_tolerance"])
        self.assertNotEqual(x["compensated"]["absolute_error"],"0")
    def test_exact_integer(self):
        _,x=run(["3","4","-2"])
        self.assertEqual(x["exact_sum"],"5")
        self.assertEqual(x["naive"]["absolute_error"],"0")
    def test_order_control(self):
        _,x=run(["10000000000000000","-10000000000000000","1"])
        self.assertEqual(x["naive"]["value"],1)
        self.assertEqual(x["compensated"]["value"],1)
    def test_lost_input_precision(self):
        _,x=run(["10000000000000001","-10000000000000000"])
        self.assertEqual(x["exact_sum"],"1")
        self.assertEqual(x["exact_binary_input_sum"],"0")
        self.assertFalse(x["compensated"]["within_tolerance"])
    def test_bad_value(self):
        self.assertEqual(run(["NaN"])[0],2)
        self.assertEqual(run([True])[0],2)
    def test_bounds(self):
        self.assertEqual(run([])[0],2)
        self.assertEqual(run(["1"]*65)[0],2)
        self.assertEqual(run(["0.0000000000001"])[0],2)
    def test_negative_tolerance(self):
        self.assertEqual(run(["1"],"-0.1")[0],2)
if __name__=="__main__": unittest.main()
