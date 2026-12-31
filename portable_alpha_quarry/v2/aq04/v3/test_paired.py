"""Independent second-occupancy oracle and actual JSON subprocess controls."""
import datetime as dt,json,random,subprocess,sys,unittest
from fractions import Fraction
from pathlib import Path
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
def stamp(n):return (EPOCH+dt.timedelta(seconds=n)).isoformat(timespec="seconds").replace("+00:00","Z")
def row(a,b,v):return {"start":stamp(a),"end":stamp(b),"value":v}
def make(l,r,roll=60):
    return {"start":stamp(0),"end":stamp(60),"target_seconds":20,"rollup_seconds":roll,"left":{"unit":"m","value_semantics":"constant","intervals":l},"right":{"unit":"m","value_semantics":"constant","intervals":r}}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_paired.py")).with_name("paired.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),text=True,capture_output=True,timeout=15)
    return p.returncode,json.loads(p.stdout)
def oracle(q):
    def map_s(side):
        out={}
        for v in q[side]["intervals"]:
            a=int((dt.datetime.fromisoformat(v["start"])-EPOCH).total_seconds());b=int((dt.datetime.fromisoformat(v["end"])-EPOCH).total_seconds())
            for t in range(a,b):out[t]=Fraction(str(v["value"]))
        return out
    l,r=map_s("left"),map_s("right")
    def one(a,b):
        both=[t for t in range(a,b) if t in l and t in r]
        only_l=sum(t in l and t not in r for t in range(a,b));only_r=sum(t in r and t not in l for t in range(a,b))
        v1=sum((l[t] for t in both),Fraction(0));v2=sum((r[t] for t in both),Fraction(0))
        return {"duration_seconds":b-a,"common_seconds":len(both),"left_only_seconds":only_l,"right_only_seconds":only_r,"neither_seconds":b-a-len(both)-only_l-only_r,
                "left_common_value_seconds":str(v1),"right_common_value_seconds":str(v2),"difference_value_seconds":str(v1-v2),"common_mean_difference":str((v1-v2)/len(both)) if both else None}
    return [one(a,a+20) for a in range(0,60,20)],one(0,60)
class PairedTests(unittest.TestCase):
    def check(self,q):
        rc,out=invoke(q);self.assertEqual(rc,0,out)
        bins,total=oracle(q)
        def fields(o):return {k:o[k] for k in total}
        self.assertEqual([fields(b) for b in out["bins"]],bins)
        self.assertEqual(fields(out["summary"]),total)
        if q["rollup_seconds"]:self.assertEqual(fields(out["rollup"]["bins"][0]),total)
        self.assertTrue(all(out["checks"].values()))
        return out
    def test_partial_straddle_and_decimal(self):
        self.check(make([row(0,27,1.25),row(31,60,-4)],[row(4,15,2),row(22,41,-0.5),row(48,53,0)]))
    def test_empty_disjoint_and_zero_values(self):
        for l,r in [([],[]),([row(0,10,0)],[row(10,20,0)]),([row(0,60,0)],[]),([row(0,60,1.5)],[row(0,60,1.5)])]:self.check(make(l,r))
    def test_random_oracle(self):
        rng=random.Random(8214)
        for _ in range(28):
            sides=[]
            for side in range(2):
                pos=0;rows=[]
                while pos<60:
                    pos+=rng.randrange(0,8)
                    if pos>=60:break
                    end=min(60,pos+rng.randrange(1,15));rows.append(row(pos,end,rng.randrange(-10,11)/4));pos=end
                rng.shuffle(rows);sides.append(rows)
            self.check(make(*sides))
    def test_overlap_and_support_and_unit_refusals(self):
        q=make([row(0,15,3),row(10,20,5)],[]);self.assertEqual(invoke(q),(2,{"error":"left_interval_overlap"}))
        q=make([],[]);q["right"]["unit"]="s";self.assertEqual(invoke(q),(2,{"error":"unit_mismatch"}))
        q=make([],[]);q["left"]["value_semantics"]="interval_average";self.assertEqual(invoke(q),(2,{"error":"constant_support_required"}))
        q=make([row(-1,2,1)],[]);self.assertEqual(invoke(q),(2,{"error":"left_interval_outside_range"}))
    def test_parser_and_rollup_refusals(self):
        q=make([],[],40);self.assertEqual(invoke(q),(2,{"error":"rollup_alignment"}))
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
        q=make([row(0,1,True)],[]);self.assertEqual(invoke(q),(2,{"error":"known_numeric_value_required"}))
        q=make([],[]);q["target_seconds"]=True;self.assertEqual(invoke(q),(2,{"error":"resolution_invalid"}))
    def test_bin_boundary(self):
        q=make([],[],None);q["target_seconds"]=1;q["end"]=stamp(10000)
        rc,o=invoke(q);self.assertEqual(rc,0);self.assertEqual(len(o["bins"]),10000);self.assertEqual(o["summary"]["neither_seconds"],10000)
        q["end"]=stamp(10001);self.assertEqual(invoke(q),(2,{"error":"bin_limit"}))
    def test_no_rollup(self):
        self.check(make([row(0,60,3)],[row(0,60,2)],None))
if __name__=="__main__":unittest.main()
