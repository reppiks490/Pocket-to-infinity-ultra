"""Independent per-second polynomial/Simpson exact linear disagreement oracle."""
import datetime as dt,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
E=dt.datetime(2024,1,1,tzinfo=dt.timezone.utc)
FT=F(381,1250)**3
def stamp(t):return (E+dt.timedelta(seconds=t)).isoformat().replace("+00:00","Z")
def coll(rows,side,unit):
    return {"type":"FeatureCollection","features":[{"type":"Feature","properties":{"time_series_id":"SYNTH-"+side,"monitoring_location_id":"SYNTH-SITE-"+side,"parameter_code":"00060","statistic_id":"00000","unit_of_measure":unit,"time":stamp(t),"value":str(v) if v is not None else None,"approval_status":"Approved" if good else "Provisional","qualifier":None}} for t,v,good in rows]}
def req(l,r,gap=12,lu="m3/s",ru="m3/s",end=40):return {"start":stamp(0),"end":stamp(end),"max_gap_seconds":gap,"left":coll(l,"L",lu),"right":coll(r,"R",ru)}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_linear_disagreement.py")).with_name("linear_disagreement.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=12)
    return p.returncode,json.loads(p.stdout)
def oracle(rows,gap,unit):
    m={}
    for (a,v,g),(b,w,h) in zip(rows,rows[1:]):
        if not g or not h or v is None or w is None or b-a>gap or v<0 or w<0:continue
        for t in range(a,b):
            k=FT if unit=="ft3/s" else F(1)
            m[t]=[k*(F(v)+(F(w)-F(v))*F(t+i-a,b-a)) for i in (0,1)]
    return m
class Tests(unittest.TestCase):
    def check(self,l,r,gap=12,lu="m3/s",ru="m3/s",end=40):
        rc,o=invoke(req(l,r,gap,lu,ru,end));self.assertEqual(rc,0,o)
        L,R=oracle(l,gap,lu),oracle(r,gap,ru);pos=neg=sq=F(0);common=set(L)&set(R)
        for t in common:
            a,b=[x-y for x,y in zip(L[t],R[t])]
            signed=(a+b)/2
            absolute= (abs(a)+abs(b))/2 if a*b>=0 else (a*a+b*b)/(2*(abs(a)+abs(b)))
            pos+=(absolute+signed)/2;neg+=(absolute-signed)/2
            # Independent Simpson exact integral of quadratic, not production lobe formula.
            sq+=(a*a+4*((a+b)/2)**2+b*b)/6
        s=o["summary"];self.assertEqual(F(s["common_seconds_exact"]),len(common))
        for k,v in (("positive_volume_m3_exact",pos),("negative_volume_magnitude_m3_exact",neg),("signed_volume_m3_exact",pos-neg),("absolute_volume_m3_exact",pos+neg),("squared_disagreement_integral_exact",sq)):
            self.assertEqual(F(s[k]),v)
        self.assertEqual(F(s["mae_rate_m3_s_exact"]) if common else s["mae_rate_m3_s_exact"],(pos+neg)/len(common) if common else None)
        self.assertEqual(F(s["mse_rate_squared_exact"]) if common else s["mse_rate_squared_exact"],sq/len(common) if common else None)
        self.assertTrue(all(o["checks"].values()));return o
    def test_fractional_crossing(self):
        o=self.check([(0,0,1),(2,6,1)],[(0,2,1),(2,2,1)])
        s=o["summary"];self.assertEqual(F(s["absolute_volume_m3_exact"]),F(10,3));self.assertEqual(F(s["squared_disagreement_integral_exact"]),8)
        self.assertEqual(F(o["common_intervals"][0]["zero_crossing_seconds_from_start_exact"]),F(2,3))
    def test_cancel_and_endpoint_zero(self):
        o=self.check([(0,2,1),(10,0,1)],[(0,1,1),(10,1,1)]);self.assertEqual(F(o["summary"]["signed_volume_m3_exact"]),0);self.assertEqual(F(o["summary"]["absolute_volume_m3_exact"]),5)
        self.check([(0,1,1),(10,2,1)],[(0,1,1),(10,1,1)])
    def test_partial_gaps_units_empty(self):
        self.check([(0,1,1),(10,3,1),(20,2,0),(30,4,1),(40,5,1)],[(5,2,1),(15,4,1),(25,1,1),(35,2,1)],lu="ft3/s")
        self.check([(0,1,1),(5,2,1)],[(15,1,1),(20,2,1)])
        self.check([(0,1,1),(10,1,1)],[(0,1,1),(10,1,1)])
    def test_random_oracle(self):
        rng=random.Random(57)
        for _ in range(24):
            sides=[]
            for _ in range(2):sides.append([(t,rng.randint(0,12),rng.random()>.25) for t in sorted(rng.sample(range(41),7))])
            self.check(*sides,gap=rng.randint(4,14))
    def test_fractional_time(self):
        q=req([(0,0,1),(2,4,1)],[(.25,2,1),(1.75,2,1)])
        rc,o=invoke(q);self.assertEqual(rc,0,o);s=o["summary"]
        self.assertEqual(F(s["common_seconds_exact"]),F(3,2));self.assertEqual(F(s["signed_volume_m3_exact"]),0)
        self.assertEqual(F(s["absolute_volume_m3_exact"]),F(9,8));self.assertEqual(F(s["squared_disagreement_integral_exact"]),F(9,8))
    def test_refusals(self):
        q=req([(0,0,1),(2,4,1)],[(3,2,1),(4,2,1)]);q["left"]["features"][0]["properties"]["monitoring_location_id"]="REAL"
        self.assertEqual(invoke(q),(2,{"error":"synthetic_identity_required"}))
        q=req([(0,0,1),(2,4,1)],[(3,2,1),(4,2,1)]);q["end"]=stamp(1)
        self.assertEqual(invoke(q),(2,{"error":"sample_outside_window"}))
        self.assertEqual(invoke(req([(0,0,1)],[(1,2,1)],gap=0)),(2,{"error":"gap_limit"}))
        self.assertEqual(invoke('{"a":0,"a":1}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
