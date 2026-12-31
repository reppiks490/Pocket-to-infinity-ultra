"""Independent per-second affine inequality oracle for strict tolerance episodes."""
import datetime as dt,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
E=dt.datetime(2024,1,1,tzinfo=dt.timezone.utc)
FT=F(381,1250)**3
def stamp(t):return (E+dt.timedelta(seconds=t)).isoformat().replace("+00:00","Z")
def coll(rows,side,unit):
    return {"type":"FeatureCollection","features":[{"type":"Feature","properties":{"time_series_id":"SYNTH-"+side,"monitoring_location_id":"SYNTH-SITE-"+side,"parameter_code":"00060","statistic_id":"00000","unit_of_measure":unit,"time":stamp(t),"value":str(v) if v is not None else None,"approval_status":"Approved" if good else "Provisional","qualifier":None}} for t,v,good in rows]}
def req(l,r,tol="1",minimum="2",gap=12,lu="m3/s",ru="m3/s",end=40):
    p={"start":stamp(0),"end":stamp(end),"max_gap_seconds":gap,"left":coll(l,"L",lu),"right":coll(r,"R",ru)}
    return {"casebook_request":p,"tolerance_m3_s":tol,"minimum_duration_seconds":minimum}
def invoke(q,raw=False):
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_linear_episodes.py")).with_name("linear_episodes.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=12)
    return p.returncode,json.loads(p.stdout)
def model(rows,gap,unit):
    m={}
    for (a,v,g),(b,w,h) in zip(rows,rows[1:]):
        if not g or not h or v is None or w is None or b-a>gap or v<0 or w<0:continue
        for t in range(a,b):
            k=FT if unit=="ft3/s" else F(1)
            m[t]=[k*(F(v)+(F(w)-F(v))*F(t+i-a,b-a)) for i in (0,1)]
    return m
def greater(a,b,tol):
    # Independent solve one affine >tol inequality on [0,1), not production cut/midpoint classification.
    if a>tol and b>tol:return [(F(0),F(1),True)]
    if a>tol and b<=tol:return [(F(0),(a-tol)/(a-b),True)]
    if a<=tol and b>tol:return [((tol-a)/(b-a),F(1),False)]
    return []
def oracle(l,r,tol,minimum,gap,lu,ru):
    L,R=model(l,gap,lu),model(r,gap,ru);common=sorted(set(L)&set(R));tol,minimum=F(tol),F(minimum);chunks=[];equal=F(0)
    for t in common:
        a,b=[x-y for x,y in zip(L[t],R[t])]
        if a==b and abs(a)==tol:equal+=1
        for x,y,inc in greater(a,b,tol)+greater(-a,-b,tol):chunks.append((t+x,t+y,inc))
    chunks.sort();runs=[]
    for x,y,inc in chunks:
        if runs and runs[-1][1]==x and inc:runs[-1][1]=y
        else:runs.append([x,y,inc])
    above=sum((y-x for x,y,_ in runs),F(0));qualified=sum((y-x for x,y,_ in runs if y-x>=minimum),F(0))
    return runs,[F(len(common))-above-equal,equal,above,qualified,F(len(common))]
class Tests(unittest.TestCase):
    def check(self,l,r,tol="1",minimum="2",gap=12,lu="m3/s",ru="m3/s",end=40):
        rc,o=invoke(req(l,r,tol,minimum,gap,lu,ru,end));self.assertEqual(rc,0,o);runs,s=oracle(l,r,tol,minimum,gap,lu,ru)
        out=o["summary"];self.assertEqual([F(out[x]) for x in ("below_seconds_exact","equal_seconds_exact","above_seconds_exact","qualifying_above_seconds_exact","common_seconds_exact")],s)
        self.assertEqual([(F(x["start_offset_seconds_exact"]),F(x["end_offset_seconds_exact"]),x["start_included"]) for x in o["episodes"]],[tuple(x) for x in runs])
        self.assertTrue(all(x["qualifies"]==(F(x["duration_seconds_exact"])>=F(minimum)) and x["end_included"] is False for x in o["episodes"]))
        self.assertTrue(all(o["checks"].values()));return o
    def test_fractional_crossings(self):
        # Difference −2→4 in 2s, tolerance1: above [0,1/3), (1,2), latter qualifies at 1s.
        o=self.check([(0,0,1),(2,6,1)],[(0,2,1),(2,2,1)],minimum="1")
        self.assertEqual(F(o["summary"]["above_seconds_exact"]),F(4,3));self.assertEqual(F(o["summary"]["qualifying_above_seconds_exact"]),1)
        self.assertEqual([F(x) for x in o["segments"][0]["nonconstant_segment_threshold_offsets_from_window_start_exact"]],[F(1,3),F(1)])
    def test_isolated_equality_break(self):
        o=self.check([(0,3,1),(2,1,1),(4,3,1)],[(0,0,1),(4,0,1)],minimum="3")
        self.assertEqual(len(o["episodes"]),2);self.assertEqual(F(o["summary"]["qualifying_above_seconds_exact"]),0);self.assertFalse(o["episodes"][1]["start_included"])
        self.check([(0,0,1),(2,4,1)],[(0,2,1),(2,2,1)],tol="0",minimum="1")
    def test_plateau_gap_units_empty(self):
        self.check([(0,2,1),(10,2,1),(20,1,0),(30,2,1),(40,2,1)],[(0,0,1),(10,0,1),(20,0,1),(30,0,1),(40,0,1)],minimum="12")
        self.check([(0,1,1),(10,1,1)],[(0,0,1),(10,0,1)])
        self.check([(0,1,1),(5,2,1)],[(15,1,1),(20,2,1)])
        self.check([(0,1,1),(10,5,1)],[(0,0,1),(10,0,1)],lu="ft3/s",tol="0.07")
    def test_random(self):
        rng=random.Random(132)
        for _ in range(22):
            sides=[]
            for _ in range(2):sides.append([(x,rng.randrange(10),rng.random()>.2) for x in sorted(rng.sample(range(41),7))])
            self.check(*sides,tol=str(rng.randrange(0,5)/2),minimum=str(rng.randrange(1,9)/2),gap=rng.randint(4,13))
    def test_fractional_time(self):
        q=req([(0,0,1),(2,4,1)],[(.25,0,1),(1.75,0,1)],tol="2",minimum=".75")
        rc,o=invoke(q);self.assertEqual(rc,0,o);self.assertEqual(F(o["summary"]["above_seconds_exact"]),F(3,4));self.assertEqual(F(o["summary"]["qualifying_above_seconds_exact"]),F(3,4))
    def test_refusals(self):
        q=req([(0,0,1)],[(1,2,1)],tol="-1");self.assertEqual(invoke(q),(2,{"error":"negative_tolerance"}))
        q=req([(0,0,1)],[(1,2,1)],minimum="0");self.assertEqual(invoke(q),(2,{"error":"duration_threshold_invalid"}))
        q=req([(0,0,1)],[(1,2,1)]);q["casebook_request"]["left"]["features"][0]["properties"]["monitoring_location_id"]="REAL";self.assertEqual(invoke(q),(2,{"error":"synthetic_identity_required"}))
        self.assertEqual(invoke('{"x":1,"x":2}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
