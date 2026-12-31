import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("rate_duration.py")
def run(rows):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"segments":[{"rate":r,"rate_unit":u,"duration":d,"duration_unit":du} for r,u,d,du in rows]}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class Rate(unittest.TestCase):
    def test_distance(self):
        rc,x=run([("36","km/h","30","min"),("5","m/s","60","s")])
        self.assertEqual(rc,0);self.assertEqual(x["total_quantity"],"18300")
        self.assertEqual(x["quantity_unit"],"m")
        self.assertEqual(x["total_seconds"],"1860");self.assertEqual(x["mean_rate_per_second"],"305/31")
    def test_volume(self):
        _,x=run([("3","L/min","20","s"),("50","mL/s","1","min")])
        self.assertEqual(x["total_quantity"],"4");self.assertEqual(x["quantity_unit"],"L")
    def test_signed_net(self):
        _,x=run([("10","items/h","1","h"),("-5","items/h","2","h")])
        self.assertEqual(x["total_quantity"],"0");self.assertEqual(x["mean_rate_per_second"],"0")
    def test_split_invariance(self):
        _,a=run([("36","km/h","60","min")]);_,b=run([("36","km/h","25","min"),("10","m/s","35","min")])
        self.assertEqual(a["total_quantity"],b["total_quantity"])
        self.assertEqual(a["mean_rate_per_second"],b["mean_rate_per_second"])
    def test_mixed_dimension(self):
        self.assertEqual(run([("1","m/s","1","s"),("1","L/min","1","s")])[0],2)
    def test_zero_duration(self):
        self.assertEqual(run([("1","m/s","0","s")])[0],2)
    def test_bad_unit(self):
        self.assertEqual(run([("1","m","1","s")])[0],2)
    def test_decimal_tiny(self):
        _,x=run([("0.001","mL/s","0.001","s")]);self.assertEqual(x["total_quantity"],"1/1000000000")
if __name__=="__main__":unittest.main()
