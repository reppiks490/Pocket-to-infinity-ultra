import json,subprocess,sys,unittest
from pathlib import Path
from fractions import Fraction as F
script=Path(__file__).with_name("unit_trim.py")
def raw(d,u,rows,t="1/4"):
    return json.dumps({"dimension":d,"output_unit":u,"trim_each_tail":t,"observations":[{"value":str(v),"unit":unit,"weight":str(w)} for v,unit,w in rows]},sort_keys=True).encode()
def call(data):
    p=subprocess.run([sys.executable,"-B",str(script)],input=data,capture_output=True,timeout=5)
    if p.returncode:raise AssertionError(p.stderr)
    return json.loads(p.stdout)
class UnitTrim(unittest.TestCase):
    def test_mixed_temperature(self):
        rows=[(0,"C",1),(50,"F",2),("373.15","K",1)]
        a=call(raw("temperature_absolute","C",rows))
        self.assertEqual([r["normalized_value"] for r in a.get("normalized_observations",[])],["0","10","100"])
        self.assertEqual((a["worksheet"]["mean"],a["worksheet"]["trimmed_mean"]),("30","10"))
    def test_affine_output(self):
        rows=[(-40,"C",1),(32,"F",2),("373.15","K",1)]
        c=call(raw("temperature_absolute","C",rows));f=call(raw("temperature_absolute","F",rows));k=call(raw("temperature_absolute","K",rows))
        for prop in ("mean","median","trimmed_mean","winsorized_mean","retained_min","retained_max"):
            self.assertEqual(F(f["worksheet"][prop]),F(c["worksheet"][prop])*F(9,5)+32)
            self.assertEqual(F(k["worksheet"][prop]),F(c["worksheet"][prop])+F(27315,100))
        self.assertEqual(c["worksheet"]["retained_weight"],f["worksheet"]["retained_weight"])
    def test_temperature_differences_no_offset(self):
        a=call(raw("temperature_difference","C",[(18,"F",1),(10,"K",1),(10,"C",1)],"0"))
        self.assertEqual([r["normalized_value"] for r in a["normalized_observations"]],["10","10","10"])
        self.assertEqual(a["worksheet"]["mean"],"10")
    def test_length_and_mass(self):
        a=call(raw("length","cm",[(1,"m",1),(1000,"mm",1),(100,"cm",1)],"0"))
        b=call(raw("mass","g",[(1,"kg",1),(1000000,"mg",1),(1000,"g",1)],"0"))
        self.assertEqual((a["worksheet"]["mean"],b["worksheet"]["mean"]),("100","1000"))
        c=call(raw("length","cm",[(1,"in",1),(254,"mm",1)],"0"))
        self.assertEqual([r["normalized_value"] for r in c["normalized_observations"]],["127/50","127/5"])
    def test_boundaries_and_negative_difference(self):
        a=call(raw("temperature_absolute","K",[("-459.67","F",1),("-273.15","C",1),(0,"K",1)],"0"))
        self.assertEqual(a["worksheet"]["mean"],"0")
        b=call(raw("temperature_difference","C",[(-18,"F",1),(-10,"K",1),(-10,"C",1)],"0"))
        self.assertEqual(b["worksheet"]["mean"],"-10")
        c=call(raw("length","cm",[(i,"m",1) for i in range(64)],"1/4"))
        self.assertEqual((c["worksheet"]["trimmed_mean"],c["worksheet"]["retained_weight"]),("3150","32"))
    def test_refusals(self):
        for data in [raw("temperature_absolute","K",[(-1,"K",1)]),raw("length","cm",[(1,"kg",1)]),raw("mass","g",[(-1,"g",1)]),raw("temperature_absolute","C",[(20,"c",1)]),raw("length","m",[(1,"m",0)]),raw("length","m",[("1/999999999989","in",1)]),b'{}']:
            p=subprocess.run([sys.executable,"-B",str(script)],input=data,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""),p.stderr)
if __name__=="__main__":unittest.main()
