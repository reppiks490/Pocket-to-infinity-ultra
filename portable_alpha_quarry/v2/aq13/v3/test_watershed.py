"""Independent analytic integer-second midpoint hydrograph oracle and actual CLI cases."""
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
    cmd=[sys.executable,"-B",str(Path(globals().get("__file__","test_watershed.py")).with_name("watershed.py"))]
    p=subprocess.run(cmd,input=q if raw else json.dumps(q),capture_output=True,text=True,timeout=12)
    return p.returncode,json.loads(p.stdout)
def oracle(rows,gap,unit,n):
    data={}
    for a,b in zip(rows,rows[1:]):
        x,y,g=a;xx,yy,gg=b
        if not g or not gg or y is None or yy is None or xx-x>gap or y<0 or yy<0:continue
        for k in range(x,xx):
            data[k]=(F(y)+(F(yy)-F(y))*(F(k-x)+F(1,2))/(xx-x))*(FT if unit=="ft3/s" else 1)
    return data
class Tests(unittest.TestCase):
    def check(self,l,r,gap=12,lu="m3/s",ru="m3/s",end=40):
        rc,o=invoke(req(l,r,gap,lu,ru,end));self.assertEqual(rc,0,o)
        l,r=oracle(l,gap,lu,end),oracle(r,gap,ru,end);common=set(l)&set(r);total=o["comparison"]
        self.assertEqual([F(total[k]) for k in ("common_seconds_exact","left_only_seconds_exact","right_only_seconds_exact","neither_seconds_exact")],[len(common),len(set(l)-set(r)),len(set(r)-set(l)),end-len(set(l)|set(r))])
        if common:
            a=sum(l[t] for t in common);b=sum(r[t] for t in common)
            self.assertEqual(F(total["left_common_volume_m3_exact"]),a);self.assertEqual(F(total["right_common_volume_m3_exact"]),b);self.assertEqual(F(total["difference_m3_exact"]),a-b)
        else:self.assertIsNone(total["difference_m3_exact"])
        self.assertTrue(all(o["checks"].values()));return o
    def test_partial_support_gaps_and_mixed_units(self):
        self.check([(0,1,1),(10,3,1),(20,2,0),(30,4,1),(40,5,1)],[(5,2,1),(15,4,1),(25,1,1),(35,2,1)],lu="ft3/s")
    def test_no_common_and_window_edges(self):
        self.check([(0,0,1),(5,0,1)],[(15,1,1),(20,2,1)])
        self.check([(3,1,1)],[(4,2,1)])
        self.check([(3,1,0),(5,2,1)],[(4,2,0),(9,2,1)])
    def test_exact_conversion_and_zero(self):
        self.check([(0,1,1),(10,1,1)],[(0,0,1),(10,0,1)],lu="ft3/s")
    def test_random(self):
        rng=random.Random(61)
        for _ in range(22):
            rows=[]
            for _ in range(2):
                times=sorted(rng.sample(range(41),7));rows.append([(t,rng.randint(0,9),rng.random()>.25) for t in times])
            self.check(*rows,gap=rng.randint(4,13))
    def test_fractional_overlap(self):
        q=req([(0,0,1),(2,4,1)],[(.5,2,1),(1.5,2,1)])
        rc,o=invoke(q);self.assertEqual(rc,0,o);c=o["comparison"]
        self.assertEqual(F(c["common_seconds_exact"]),1);self.assertEqual(F(c["left_common_volume_m3_exact"]),2);self.assertEqual(F(c["right_common_volume_m3_exact"]),2)
    def test_quality_duplicate_missing_and_accessible_output(self):
        q=req([(0,1,1),(10,2,1),(20,None,1),(30,3,1),(40,4,1)],[(0,1,1),(10,2,1),(20,3,1),(30,4,1),(40,5,1)])
        q["left"]["features"].append(q["left"]["features"][1])
        q["right"]["features"][2]["properties"]["qualifier"]="suspect"
        rc,o=invoke(q);self.assertEqual(rc,0,o)
        self.assertEqual(o["left"]["source_receipt"]["row_reason_counts"]["duplicate_timestamp"],2)
        self.assertEqual(o["left"]["source_receipt"]["row_reason_counts"]["missing_value"],1)
        self.assertEqual(o["right"]["source_receipt"]["row_reason_counts"]["qualified_or_unknown"],1)
        self.assertEqual(F(o["comparison"]["common_seconds_exact"]),10)
        self.assertIn('<th scope="row">',o["report_html"]);self.assertIn("Matched modeled support",o["report_html"]);self.assertIn("Left minus right",o["report_text"])
    def test_refusals(self):
        q=req([(0,0,1),(2,4,1)],[(3,2,1),(4,2,1)]);q["left"]["features"][0]["properties"]["monitoring_location_id"]="REAL"
        self.assertEqual(invoke(q),(2,{"error":"synthetic_identity_required"}))
        q=req([(0,0,1),(2,4,1)],[(3,2,1),(4,2,1)]);q["end"]=stamp(1)
        self.assertEqual(invoke(q),(2,{"error":"sample_outside_window"}))
        self.assertEqual(invoke(req([(0,0,1)],[(1,2,1)],gap=0)),(2,{"error":"gap_limit"}))
        self.assertEqual(invoke('{"a":0,"a":1}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
