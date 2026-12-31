import datetime as dt,json,pathlib,random,subprocess,sys,unittest
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
def utc(sec):return dt.datetime.fromtimestamp(sec,dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def req(start=0,width=10,count=2):
    return {"start":utc(start),"end":utc(start+width*count),"target_seconds":width,"value_semantics":"constant","coverage_policy":"report","intervals":[]}
def interval(a,b,v):return {"start":utc(a),"end":utc(b),"value":v}
def frac(v):return Fraction(v) if v is not None else None
def cli(q=None,raw=None):
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"duration_weighted.py")],input=raw if raw is not None else json.dumps(q).encode(),capture_output=True,timeout=10)
    return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def test_weighted_average_not_count(self):
        q=json.loads((HERE/"example.json").read_text());code,r=cli(q);self.assertEqual(code,0)
        b=r["bins"][0];self.assertEqual((b["covered_seconds"],b["uncovered_seconds"],b["value_seconds"],b["covered_duration_mean"]),(40,20,"200","5"))
        self.assertEqual(r["bins"][1]["covered_duration_mean"],"1/10")
        self.assertEqual(r["summary"]["value_seconds"],"206")
        self.assertEqual(r["summary"]["covered_duration_mean"],"103/50")
    def test_seeded_independent_seconds_oracle(self):
        rng=random.Random(20261231)
        for case in range(25):
            width=rng.randint(2,15);count=rng.randint(1,4);start=width*rng.randint(-5,5)
            q=req(start,width,count);q["value_semantics"]=rng.choice(["interval_average","constant"])
            cells={}
            for k in range(count):
                cursor=start+k*width;end=cursor+width
                while cursor<end:
                    duration=min(end-cursor,rng.randint(1,4))
                    if rng.randrange(4):
                        cents=rng.randint(-35,35)
                        q["intervals"].append(interval(cursor,cursor+duration,cents/100))
                        for x in range(cursor,cursor+duration):cells[x]=Fraction(cents,100)
                    cursor+=duration
            rng.shuffle(q["intervals"])
            code,out=cli(q);self.assertEqual(code,0)
            for k,b in enumerate(out["bins"]):
                vals=[v for x,v in cells.items() if start+k*width<=x<start+(k+1)*width]
                self.assertEqual(b["covered_seconds"],len(vals))
                self.assertEqual(b["uncovered_seconds"],width-len(vals))
                self.assertEqual(frac(b["value_seconds"]),sum(vals,Fraction(0)))
                self.assertEqual(frac(b["covered_duration_mean"]),sum(vals,Fraction(0))/len(vals) if vals else None)
            self.assertEqual(frac(out["summary"]["value_seconds"]),sum(cells.values(),Fraction(0)))
            self.assertTrue(all(out["summary"]["checks"].values()))
    def test_empty_zero_support_and_full_coverage(self):
        q=req();code,r=cli(q);self.assertEqual(code,0);self.assertIsNone(r["summary"]["covered_duration_mean"]);self.assertEqual(r["summary"]["value_seconds"],"0")
        q["coverage_policy"]="reject";self.assertEqual(cli(q),(2,{"error":"uncovered_duration_rejected"}))
        q["intervals"]=[interval(10,20,-1),interval(0,3,0),interval(3,10,1)]
        code,r=cli(q);self.assertEqual(code,0);self.assertEqual(r["summary"]["covered_seconds"],20);self.assertEqual(r["summary"]["covered_duration_mean"],"-3/20")
    def test_refuse_overlap_straddle_and_invalid_support(self):
        for items,reason in (([interval(0,7,1),interval(6,10,2)],"interval_overlap"),
         ([interval(5,11,1)],"interval_straddles_target_boundary"),
         ([interval(10,10,1)],"interval_duration_invalid"),
         ([interval(-1,5,1)],"interval_outside_range"),
         ([interval(0,5,None)],"known_numeric_value_required"),
         ([interval(0,5,True)],"known_numeric_value_required"),
         ([interval(0,5,"1")],"known_numeric_value_required")):
            q=req();q["intervals"]=items;self.assertEqual(cli(q),(2,{"error":reason}))
        q=req();q["value_semantics"]="point";self.assertEqual(cli(q),(2,{"error":"known_support_semantics_required"}))
    def test_boundary_and_numeric_exact(self):
        q=req(0,1,10000);code,r=cli(q);self.assertEqual(code,0);self.assertEqual(len(r["bins"]),10000)
        q["end"]=utc(10001);self.assertEqual(cli(q),(2,{"error":"bin_limit"}))
        q=req();q["start"]=utc(1);self.assertEqual(cli(q),(2,{"error":"range_alignment"}))
        q=req();q["intervals"]=[interval(0,1,0)]
        raw=json.dumps(q).replace('"value": 0','"value": 1e-100')
        self.assertEqual(frac(cli(raw=raw.encode())[1]["summary"]["value_seconds"]),Fraction(1,10**100))
        raw=raw.replace("1e-100","1e-101");self.assertEqual(cli(raw=raw.encode()),(2,{"error":"numeric_limit"}))
    def test_parser_controls(self):
        q=req();raw=json.dumps(q).replace('"target_seconds": 10','"target_seconds": 10,"target_seconds":10')
        self.assertEqual(cli(raw=raw.encode()),(2,{"error":"duplicate_json_key"}))
        self.assertEqual(cli(raw=b' '* (8*1024*1024+1)),(2,{"error":"input_limit"}))
        self.assertEqual(cli(raw=b'\xff'),(2,{"error":"invalid_request"}))
        self.assertEqual(cli(raw=b'NaN'),(2,{"error":"nonfinite"}))
if __name__=="__main__":unittest.main()
