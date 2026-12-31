import datetime as dt,json,pathlib,random,subprocess,sys,unittest
from fractions import Fraction
SCRIPT=pathlib.Path(__file__).resolve().parent/"aggregate.py"
def run(req):
    data=req if isinstance(req,bytes) else json.dumps(req).encode()
    command=[sys.executable,"-I","-B"]
    if "AGGREGATE_SOURCE" in globals():
        command += ["-c",AGGREGATE_SOURCE]
    else:
        command += [str(SCRIPT)]
    p=subprocess.run(command,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
def stamp(n):
    return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=n)).isoformat().replace("+00:00","Z")
def request(rows=(),src=60,tgt=300,end=900,**kwargs):
    return {"start":stamp(0),"end":stamp(end),"source_seconds":src,"target_seconds":tgt,
            "null_policy":"skip","missing_policy":"count","observations":[{"timestamp":stamp(t),"value":v} for t,v in rows],**kwargs}
class Tests(unittest.TestCase):
    def test_example(self):
        rc,r=run(request([(240,3),(0,0),(60,None),(120,1),(300,2)]))
        self.assertEqual(rc,0)
        b=r["bins"]
        self.assertEqual({k:b[0][k] for k in ("observed","count","null_count","missing_count","sum","min","max","mean","first","last")},
                         {"observed":4,"count":3,"null_count":1,"missing_count":1,"sum":"4","min":"0","max":"3","mean":"4/3","first":"0","last":"3"})
        self.assertEqual((b[1]["sum"],b[1]["start"],b[2]["sum"],b[2]["missing_count"]),("2",stamp(300),None,5))
        self.assertEqual(r["summary"]["input_sum"],"6")
        self.assertTrue(all(r["summary"]["checks"].values()))
    def test_decimal_exact(self):
        rc,r=run(request([(0,0.1),(60,0.2),(120,-0.3)]))
        self.assertEqual(rc,0);self.assertEqual(r["bins"][0]["sum"],"0");self.assertEqual(r["bins"][0]["mean"],"0")
    def test_refusals(self):
        cases=[(request(src=60,tgt=30),"resolution_not_coarser_multiple"),
               (request(src=60,tgt=90),"resolution_not_coarser_multiple"),
               (request(end=901),"range_alignment"),(request([(1,1)]),"source_misalignment"),
               (request([(900,1)]),"observation_outside_range"),(request([(0,1),(0,2)]),"timestamp_duplicate"),
               (request([(0,None)],null_policy="reject"),"null_rejected"),
               (request([(0,1)],missing_policy="reject"),"missing_rejected"),
               (request([(0,True)]),"numeric_required"),
               (request([(0,"1")]),"numeric_required"),
               (request([(0,10**51)]),"numeric_limit"),
               (request(start="2026-01-01T00:00:00+00:00"),"timestamp_requires_utc_seconds"),
               (request(start="2026-01-01T00:00:60Z"),"timestamp_invalid")]
        for req,reason in cases:
            self.assertEqual(run(req),(2,{"error":reason}),reason)
    def test_strict_json(self):
        for raw,error in [(b'{"a":1,"a":2}',"duplicate_json_key"),(b'NaN',"nonfinite"),(b"{","invalid_request")]:
            self.assertEqual(run(raw),(2,{"error":error}))
        self.assertEqual(run(b" "*8388609),(2,{"error":"input_limit"}))
    def test_no_missing(self):
        rc,r=run(request([(0,1),(60,None)],src=60,tgt=120,end=120,missing_policy="reject"))
        self.assertEqual(rc,0);self.assertEqual(r["summary"]["missing_count"],0)
    def test_equal_resolution(self):
        rc,r=run(request([(0,7)],src=60,tgt=60,end=60))
        self.assertEqual((rc,r["bins"][0]["sum"],r["bins"][0]["mean"]),(0,"7","7"))
    def test_bounded_ranges(self):
        self.assertEqual(run(request(src=1,tgt=1,end=10001)),(2,{"error":"bin_limit"}))
        self.assertEqual(run(request(src=1,tgt=60,end=60,observations=[{"timestamp":stamp(0),"value":0}]*100001)),(2,{"error":"row_limit"}))
    def test_independent_oracle(self):
        rng=random.Random(242)
        for _ in range(12):
            src=rng.choice([1,2,5,10,15,30,60]);tgt=src*rng.choice([2,3,5,10]);n=rng.randrange(2,14);end=tgt*n
            epoch=int(dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp())
            if epoch%tgt:
                tgt=src*2;end=tgt*n
            self.assertEqual(epoch%tgt,0)
            rows=[(t,rng.choice([None,-11,0,4,9])) for t in range(0,end,src) if rng.random()>.28]
            rng.shuffle(rows)
            rc,r=run(request(rows,src,tgt,end));self.assertEqual(rc,0)
            table=dict(rows)
            for i,b in enumerate(r["bins"]):
                timestamps=list(range(i*tgt,(i+1)*tgt,src))
                vals=[table[t] for t in timestamps if t in table and table[t] is not None]
                obs=sum(t in table for t in timestamps)
                self.assertEqual((b["observed"],b["missing_count"],b["count"],b["null_count"]),(obs,len(timestamps)-obs,len(vals),obs-len(vals)))
                for k,x in {"sum":sum(vals) if vals else None,"mean":Fraction(sum(vals),len(vals)) if vals else None,"min":min(vals) if vals else None,"max":max(vals) if vals else None,"first":vals[0] if vals else None,"last":vals[-1] if vals else None}.items():
                    self.assertEqual(None if b[k] is None else Fraction(b[k]),x)
if __name__=="__main__":unittest.main()
