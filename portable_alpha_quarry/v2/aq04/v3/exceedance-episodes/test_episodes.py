"""Independent per-second known-support occupancy and contiguous episode oracle."""
import datetime as dt,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
E=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
def ts(n):return (E+dt.timedelta(seconds=n)).isoformat().replace("+00:00","Z")
def rows(xs):return [{"start":ts(a),"end":ts(b),"value":v} for a,b,v in xs]
def req(l,r,tol=1,minimum=5,roll=60,end=60):
    p={"start":ts(0),"end":ts(end),"target_seconds":20,"rollup_seconds":roll,"left":{"unit":"m","value_semantics":"constant","intervals":rows(l)},"right":{"unit":"m","value_semantics":"constant","intervals":rows(r)}}
    return {"paired_request":p,"tolerance":tol,"minimum_duration_seconds":minimum}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_episodes.py")).with_name("episodes.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=20)
    return p.returncode,json.loads(p.stdout)
def oracle(l,r,tol,minimum,end):
    def mapv(q):return {t:F(str(v)) for a,b,v in q for t in range(a,b)}
    L,R=mapv(l),mapv(r);tol=F(str(tol));status={}
    for t in set(L)&set(R):
        d=abs(L[t]-R[t]);status[t]="above" if d>tol else "equal" if d==tol else "below"
    runs=[];i=0
    while i<end:
        if status.get(i)!="above":i+=1;continue
        a=i
        while i<end and status.get(i)=="above":i+=1
        runs.append((a,i))
    qual={t for a,b in runs if b-a>=minimum for t in range(a,b)}
    def stats(a,b):
        z={k+"_seconds":sum(status.get(t)==k for t in range(a,b)) for k in ("below","equal","above")}
        z["common_seconds"]=sum(z.values());z["qualifying_above_seconds"]=sum(t in qual for t in range(a,b));z["nonqualifying_above_seconds"]=z["above_seconds"]-z["qualifying_above_seconds"];return z
    return runs,[stats(a,a+20) for a in range(0,end,20)],stats(0,end)
class Tests(unittest.TestCase):
    def check(self,l,r,tol=1,minimum=5,roll=60,end=60):
        q=req(l,r,tol,minimum,roll,end);rc,o=invoke(q);self.assertEqual(rc,0,o)
        runs,bins,total=oracle(l,r,tol,minimum,end)
        keys=set(total)
        self.assertEqual([{k:x[k] for k in keys} for x in o["bins"]],bins);self.assertEqual({k:o["summary"][k] for k in keys},total)
        expected=[{"start":ts(a),"end":ts(b),"duration_seconds":b-a,"qualifies":b-a>=minimum} for a,b in runs]
        self.assertEqual(o["episodes"],expected)
        if roll:self.assertEqual({k:o["rollup"]["bins"][0][k] for k in keys},total)
        self.assertTrue(all(o["checks"].values()));return o
    def test_cross_bin_and_threshold(self):
        o=self.check([(15,25,3),(25,33,-3),(33,36,1),(36,41,4)],[(0,60,0)],minimum=10)
        self.assertEqual(o["episodes"][0],{"start":ts(15),"end":ts(33),"duration_seconds":18,"qualifies":True})
        self.assertEqual(o["bins"][0]["qualifying_above_seconds"],5);self.assertEqual(o["bins"][1]["qualifying_above_seconds"],13)
    def test_no_gap_bridge_and_equality(self):
        o=self.check([(0,4,2),(5,9,2),(9,10,1),(10,14,2)],[(0,60,0)],minimum=5);self.assertEqual(o["summary"]["qualifying_above_seconds"],0)
        self.assertEqual(self.check([(0,5,2)],[(0,60,0)],minimum=5)["summary"]["qualifying_above_seconds"],5)
    def test_empty_identical_exact_fraction(self):
        for l,r,tol in [([],[],0),([(0,5,1)],[(8,10,0)],1),([(0,60,-1)],[(0,60,-1)],0),([(0,4,0.125),(4,9,-0.25)],[(0,60,0)],0.125)]:self.check(l,r,tol=tol)
        self.check([(0,60,1)],[(0,60,0)],tol=0,minimum=61,roll=None)
    def test_random(self):
        rng=random.Random(731)
        for _ in range(24):
            S=[]
            for _ in range(2):
                t=0;xs=[]
                while t<60:
                    t+=rng.randint(0,5)
                    if t>=60:break
                    b=min(60,t+rng.randint(1,12));xs.append((t,b,rng.randint(-16,16)/8));t=b
                rng.shuffle(xs);S.append(xs)
            self.check(*S,tol=rng.randint(0,8)/8,minimum=rng.randint(1,10))
    def test_boundary_refusals(self):
        q=req([],[],roll=None,end=200000);rc,o=invoke(q);self.assertEqual(rc,0);self.assertEqual(len(o["bins"]),10000)
        q["paired_request"]["end"]=ts(200020);self.assertEqual(invoke(q),(2,{"error":"bin_limit"}))
        q=req([],[],tol=-1);self.assertEqual(invoke(q),(2,{"error":"negative_tolerance"}))
        q=req([],[],minimum=0);self.assertEqual(invoke(q),(2,{"error":"duration_threshold_invalid"}))
        q=req([],[],minimum=True);self.assertEqual(invoke(q),(2,{"error":"duration_threshold_invalid"}))
        q=req([],[]);q["paired_request"]["left"]["value_semantics"]="interval_average";self.assertEqual(invoke(q),(2,{"error":"constant_support_required"}))
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
