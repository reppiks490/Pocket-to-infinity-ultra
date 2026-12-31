"""Independent per-second Fraction occupancy oracle and actual JSON CLI cases."""
import datetime as dt,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
E=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
def ts(n):return (E+dt.timedelta(seconds=n)).isoformat().replace("+00:00","Z")
def rows(xs):return [{"start":ts(a),"end":ts(b),"value":v} for a,b,v in xs]
def req(l,r,roll=60,end=60):
    return {"start":ts(0),"end":ts(end),"target_seconds":20,"rollup_seconds":roll,"left":{"unit":"m","value_semantics":"constant","intervals":rows(l)},"right":{"unit":"m","value_semantics":"constant","intervals":rows(r)}}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_disagreement.py")).with_name("disagreement.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def oracle(l,r,n):
    def by(xs):return {t:F(str(v)) for a,b,v in xs for t in range(a,b)}
    L,R=by(l),by(r)
    def calc(a,b):
        d=[L[t]-R[t] for t in range(a,b) if t in L and t in R]
        c=len(d);pos=sum((x for x in d if x>0),F(0));neg=sum((-x for x in d if x<0),F(0));s=pos-neg;abs_i=pos+neg;sq=sum((x*x for x in d),F(0))
        return {"common_seconds":c,"positive_difference_integral":str(pos),"negative_difference_magnitude_integral":str(neg),"signed_integral":str(s),"absolute_integral":str(abs_i),"squared_integral":str(sq),"mae":str(abs_i/c) if c else None,"mse":str(sq/c) if c else None,"cancellation_integral":str(abs_i-abs(s)),"cancellation_fraction":str((abs_i-abs(s))/abs_i) if abs_i else None,"opposite_signs_present":bool(pos and neg)}
    return [calc(a,a+20) for a in range(0,n,20)],calc(0,n)
class Tests(unittest.TestCase):
    def check(self,l,r,roll=60,end=60):
        rc,rep=invoke(req(l,r,roll,end));self.assertEqual(rc,0,rep)
        b,s=oracle(l,r,end)
        keys=set(s)
        self.assertEqual([{k:x[k] for k in keys} for x in rep["bins"]],b)
        self.assertEqual(rep["summary"],s)
        if roll:self.assertEqual({k:rep["rollup"]["bins"][0][k] for k in keys},s)
        self.assertTrue(all(rep["checks"].values()))
        return rep
    def test_cancellation_witness(self):
        o=self.check([(0,30,1),(30,60,-1)],[(0,60,0)])
        self.assertEqual(o["summary"]["signed_integral"],"0");self.assertEqual(o["summary"]["mae"],"1");self.assertEqual(o["summary"]["cancellation_fraction"],"1")
    def test_gaps_empty_and_identical(self):
        for l,r in [([],[]),([(0,3,2)],[(5,11,10)]),([(0,60,-3)],[(0,60,-3)]),([(0,27,1.25),(31,60,-4)],[(4,15,2),(22,41,-.5),(48,53,0)])]:self.check(l,r)
    def test_random_oracle(self):
        rng=random.Random(624)
        for _ in range(24):
            S=[]
            for _ in range(2):
                t=0;xs=[]
                while t<60:
                    t+=rng.randint(0,6)
                    if t>=60:break
                    b=min(60,t+rng.randint(1,12));xs.append((t,b,rng.randint(-30,30)/8));t=b
                rng.shuffle(xs);S.append(xs)
            self.check(*S)
    def test_no_rollup_and_decimal(self):
        self.check([(0,60,0.125)],[(0,60,-0.0625)],None)
    def test_boundary_and_refusals(self):
        q=req([],[],None,end=200000);rc,o=invoke(q);self.assertEqual(rc,0);self.assertEqual(len(o["bins"]),10000)
        q["end"]=ts(200020);self.assertEqual(invoke(q),(2,{"error":"bin_limit"}))
        q=req([(0,10,2),(5,15,4)],[]);self.assertEqual(invoke(q),(2,{"error":"left_interval_overlap"}))
        q=req([],[]);q["left"]["value_semantics"]="interval_average";self.assertEqual(invoke(q),(2,{"error":"constant_support_required"}))
        q=req([],[]);q["right"]["unit"]="s";self.assertEqual(invoke(q),(2,{"error":"unit_mismatch"}))
        q=req([],[],40);self.assertEqual(invoke(q),(2,{"error":"rollup_alignment"}))
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
