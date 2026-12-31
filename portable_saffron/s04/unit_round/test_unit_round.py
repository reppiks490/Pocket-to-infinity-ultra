import json,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).parent
def call(a):
    return subprocess.run([sys.executable,"-B",str(root/"unit_round.py")],input=json.dumps(a).encode(),capture_output=True,timeout=5)
def req(dim,items,scale=2,mode="half_even"):
    return {"dimension":dim,"scale":scale,"mode":mode,"rows":[{"id":f"R{i}","value":v,"unit":u} for i,(v,u) in enumerate(items)]}
class Tests(unittest.TestCase):
    def check(self,dim,items,expected,scale=2,mode="half_even"):
        p=call(req(dim,items,scale,mode));self.assertEqual(p.returncode,0,p.stderr)
        d=json.loads(p.stdout);self.assertIn("normalized_rows",d)
        self.assertEqual([F(x["normalized_value"]) for x in d["normalized_rows"]],list(map(F,expected)))
        self.assertEqual([x["original_value"] for x in d["normalized_rows"]],[x[0] for x in items])
        self.assertEqual([x["input_unit"] for x in d["normalized_rows"]],[x[1] for x in items])
        self.assertEqual(F(d["rounding"]["exact_total"]),sum(map(F,expected)))
        self.assertEqual(sum(x["allocated_units"] for x in d["rounding"]["rows"]),d["rounding"]["rounded_total_units"])
    def test_length(self):
        self.check("length",[("5","mm"),("0.5","cm"),("0.005","m"),("-4","mm")],["0.005","0.005","0.005","-0.004"],mode="half_away")
        self.check("length",[("1","in"),("-2.54","cm"),("0.0001","km")],["0.0254","-0.0254","0.1"],4)
    def test_mass(self):
        self.check("mass",[("1500","mg"),("0.0015","kg"),("-1.4","g")],["0.0015","0.0015","-0.0014"],3)
    def test_refusals(self):
        for a in [req("temperature_absolute",[("1","C")]),req("mass",[("1","cm")]),req("mass",[("0.00000001","mg")]),req("length",[("999999999999","km")]),req("length",[("1e2","m")])]:
            p=call(a);self.assertEqual((p.returncode,p.stdout),(2,b""))
    def test_limit(self):
        self.check("mass",[("1","mg")]*256+[("-1","mg")]*256,["0.000001"]*256+["-0.000001"]*256,6)
        p=call(req("mass",[("1","g")]*513));self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
