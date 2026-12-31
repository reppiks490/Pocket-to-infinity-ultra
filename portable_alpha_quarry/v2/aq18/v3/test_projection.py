"""Cross-runtime byte parity and independent exact contrast projection oracle."""
import copy,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
def fixture():
    return json.loads(Path(globals().get("__file__","test_projection.py")).with_name("producer-receipt.json").read_text(encoding="utf-8"))
def both(q,raw=False):
    src=q.encode() if raw else json.dumps(q,ensure_ascii=False).encode()
    root=Path(globals().get("__file__","test_projection.py")).parent
    cmds=[[sys.executable,"-B",str(root/"projection.py")],["node",str(root/"projection.js")]]
    out=[subprocess.run(c,input=src,capture_output=True,timeout=12) for c in cmds]
    return [(p.returncode,p.stdout) for p in out]
def fmt(x):x=F(x);return str(x.numerator)+"/"+str(x.denominator)
def variant(a,b,u,v,c,k):
    o=fixture();var=u+v-2*c;d=a-b
    o.update(left_value_exact=fmt(a),right_value_exact=fmt(b),difference_exact=fmt(d),difference_sign="positive" if d>0 else "negative" if d<0 else "zero",k_exact=fmt(k),variance_exact=fmt(var),zero_variance=var==0,margin_squared_exact=fmt(d*d),threshold_squared_exact=fmt(k*k*var),margin_vs_threshold="above" if d*d>k*k*var else "below" if d*d<k*k*var else "equal")
    o["diagonal_contributions"][0]["variance_exact"]=fmt(u);o["diagonal_contributions"][1]["variance_exact"]=fmt(v);o["pair_contributions"][0]["variance_exact"]=fmt(-2*c)
    o["covariance_receipt"]["covariance_exact"]=[[fmt(u),fmt(c)],[fmt(c),fmt(v)]]
    o["matrix_receipt"]["covariance_exact"]=[[fmt(x) for x in row] for row in [[u,c,u-c],[c,v,c-v],[u-c,c-v,var]]]
    rank=2 if u*v>c*c else 1 if u or v else 0
    o["covariance_rank"]=rank;o["covariance_receipt"]["covariance_rank"]=rank;o["matrix_receipt"]["input_covariance_rank"]=o["matrix_receipt"]["output_covariance_rank"]=rank
    return o
class Port(unittest.TestCase):
    def check(self,o):
        p,n=both(o);self.assertEqual(p,n);self.assertEqual(p[0],0,p)
        r=json.loads(p[1]);v=F(o["variance_exact"]);d=F(o["difference_exact"]);k=F(o["k_exact"])
        terms=[F(x["variance_exact"]) for x in o["diagonal_contributions"]+o["pair_contributions"]]
        self.assertEqual(r["signed_variance_shares_exact"],[fmt(t/v) for t in terms] if v else None)
        self.assertEqual(r["squared_margin_slack_exact"],fmt(d*d-k*k*v))
        self.assertEqual(r["relation"],o["margin_vs_threshold"]);return r
    def refuse(self,q,error,raw=False):
        p,n=both(q,raw);self.assertEqual(p,n);self.assertEqual(p[0],2);self.assertEqual(json.loads(p[1]),{"error":error})
    def test_pinned_fixture(self):
        r=self.check(fixture());self.assertEqual(r["signed_variance_shares_exact"],["4/3","1/3","-2/3"]);self.assertEqual(r["squared_margin_slack_exact"],"-8/1")
    def test_oracle_generated_variants(self):
        rng=random.Random(18)
        for _ in range(24):
            a,b=[F(rng.randint(-100,100),10) for _ in range(2)];x,y=[rng.randint(0,20) for _ in range(2)]
            self.check(variant(a,b,F(x*x,100),F(y*y,100),F(x*y*rng.randint(-10,10),1000),F(rng.randint(0,5))))
    def test_zero_singular_and_bigint(self):
        self.check(variant(1,1,F(3),F(3),F(3),2));self.check(variant(1,0,0,0,0,2))
        self.check(variant(F(10**32+1),F(10**32),F(10**28+1),F(10**28+1),F(10**28),F(3,10)))
    def test_refusal_schema_and_unicode(self):
        o=fixture();o["measurement_names"][0]="sensor_µ";self.refuse(o,"name_invalid")
        o=fixture();o["unknown"]=1;self.refuse(o,"receipt_schema")
        o=fixture();o["variance_exact"]="6/2";self.refuse(o,"rational_noncanonical")
        o=fixture();o["difference_exact"]="1"+"0"*180+"/1";self.refuse(o,"rational_invalid")
    def test_refusal_cross_receipt_and_parser(self):
        o=fixture();o["pair_contributions"][0]["variance_exact"]="-1/1";self.refuse(o,"contribution_mismatch")
        o=fixture();o["matrix_receipt"]["covariance_exact"][2][2]="9/1";self.refuse(o,"matrix_mismatch")
        o=fixture();o["threshold_squared_exact"]="11/1";self.refuse(o,"threshold_mismatch")
        self.refuse('{"schema":"x","schema":"y"}',"duplicate_json_key",True)
        self.refuse('{"x":NaN}',"invalid_request",True)
        self.refuse('{"x":1.0}',"invalid_request",True)
        self.refuse(r'{"x":"\ud800"}',"invalid_request",True)
        self.refuse('{"x":9007199254740992}',"invalid_request",True)
        self.refuse('{"x":'+'['*35+'0'+']'*35+'}',"invalid_request",True)
if __name__=="__main__":unittest.main()
