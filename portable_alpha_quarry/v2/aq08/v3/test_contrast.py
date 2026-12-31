"""Actual JSON CLI contrast tests; independent elementary contrast oracle."""
import json,random,subprocess,sys,unittest
from fractions import Fraction
from pathlib import Path
def request(a="12",b="10",u="2",v="1",rho="0.5",k="2"):
    return {"left":{"name":"left","unit":"m","value":a,"standard_uncertainty":u},"right":{"name":"right","unit":"m","value":b,"standard_uncertainty":v},"correlation":rho,"k":k}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_contrast.py")).with_name("contrast.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=12)
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def check(self,q):
        rc,o=invoke(q);self.assertEqual(rc,0,o)
        a,b=map(lambda n:Fraction(q[n]["value"]),("left","right"))
        u,v=map(lambda n:Fraction(q[n]["standard_uncertainty"]),("left","right"))
        rho=Fraction(q["correlation"]) if q["correlation"] is not None else Fraction(0)
        k=Fraction(q["k"]);var=u*u+v*v-2*rho*u*v;delta=a-b
        expected="above" if delta*delta>k*k*var else "below" if delta*delta<k*k*var else "equal"
        self.assertEqual(Fraction(o["difference_exact"]),delta)
        self.assertEqual(Fraction(o["variance_exact"]),var)
        self.assertEqual(Fraction(o["margin_squared_exact"]),delta*delta)
        self.assertEqual(Fraction(o["threshold_squared_exact"]),k*k*var)
        self.assertEqual(o["margin_vs_threshold"],expected)
        self.assertEqual(o["zero_variance"],var==0)
        self.assertEqual([Fraction(x["variance_exact"]) for x in o["diagonal_contributions"]],[u*u,v*v])
        self.assertEqual(Fraction(o["pair_contributions"][0]["variance_exact"]),-2*rho*u*v)
        self.assertEqual(Fraction(o["matrix_receipt"]["covariance_exact"][2][2]),var)
        self.assertTrue(all(o["checks"].values()))
        return o
    def test_positive_vs_negative_correlation(self):
        self.assertLess(Fraction(self.check(request(rho="0.5"))["variance_exact"]),Fraction(self.check(request(rho="-0.5"))["variance_exact"]))
    def test_singular_and_zero_variance(self):
        for q in [request(u="2",v="2",rho="1"),request(a="10",b="10",u="2",v="2",rho="1"),request(u="2",v="2",rho="-1"),request(u="0",v="0",rho=None),request(u="0",v="1",rho=None)]:self.check(q)
    def test_exact_threshold_equality(self):
        self.assertEqual(self.check(request(a="14",b="10",u="2",v="0",rho=None,k="2"))["margin_vs_threshold"],"equal")
        self.assertEqual(self.check(request(k="0"))["margin_vs_threshold"],"above")
    def test_random_oracle(self):
        rng=random.Random(911)
        for _ in range(30):
            u,v=[rng.randint(0,20) for _ in range(2)]
            q=request(str(rng.randint(-50,50)),str(rng.randint(-50,50)),str(u/10),str(v/10),str(rng.randint(-10,10)/10) if u and v else None,str(rng.randint(0,5)))
            self.check(q)
    def test_refusals(self):
        q=request();q["right"]["unit"]="s";self.assertEqual(invoke(q),(2,{"error":"unit_mismatch"}))
        q=request();q["left"]["unit"]=q["right"]["unit"]="cm";self.assertEqual(invoke(q),(2,{"error":"unsupported_unit"}))
        self.assertEqual(invoke(request(u="0",rho="0")),(2,{"error":"zero_uncertainty_requires_null_correlation"}))
        self.assertEqual(invoke(request(rho="1.1")),(2,{"error":"correlation_bounds"}))
        self.assertEqual(invoke(request(u="-1")),(2,{"error":"negative_standard_uncertainty"}))
        self.assertEqual(invoke(request(k="-1")),(2,{"error":"negative_k"}))
        self.assertEqual(invoke(request(u=".000000000001",v=".000000000001")),(2,{"error":"covariance_precision_bridge_refused"}))
    def test_parser_and_unit(self):
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
        q=request();q["left"]["unit"]=q["right"]["unit"]="kg";self.assertEqual(self.check(q)["output_dimension"],[0,1,0,0,0,0,0])
        q=request();q["left"]["value"]=1;self.assertEqual(invoke(q),(2,{"error":"invalid_decimal"}))
        q=request();q["left"]["name"]="contrast";self.assertEqual(invoke(q),(2,{"error":"reserved_name"}))
if __name__=="__main__":unittest.main()
