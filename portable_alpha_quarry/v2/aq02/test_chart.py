import csv,io,json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
def run(rows,extra=(),unit="seconds"):
    out=io.StringIO(newline="")
    wr=csv.writer(out);wr.writerow(["time","open","high","low","close",*extra]);wr.writerows(rows)
    return call(out.getvalue().encode(),unit)
def call(data,unit="seconds"):
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"chart_forensics.py"),"--timestamp-unit",unit],
                     input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
    return p.returncode,json.loads(p.stdout)
class Cases(unittest.TestCase):
    def test_ordinary_regular_not_proven(self):
        status,r=run([(0,10,13,9,11),(60,11,15,10,14),(120,14,15,12,13),(180,13,15,11,14)])
        self.assertEqual(status,0);self.assertEqual(r["classification"],"regular_timestamp_ohlc_shape")
        self.assertEqual(r["timestamps"]["cadence_us"],60000000);self.assertFalse(r["genuine_market_prices_verified"])
    def test_bricks_and_reversal(self):
        status,r=run([(0,100,102,100,102),(0,102,104,102,104),(1,102,102,100,100),(2,100,100,98,98)])
        self.assertEqual(status,0);self.assertEqual(r["classification"],"fixed_brick_candidate")
        self.assertEqual(r["brick"]["continuations"],2);self.assertEqual(r["brick"]["reversals"],1)
        self.assertEqual(r["timestamps"]["duplicate_observations"],1)
    def test_fixed_body_not_enough(self):
        _,r=run([(0,1,3,1,3),(60,8,10,8,10),(120,7,9,7,9),(180,12,14,12,14)])
        self.assertEqual(r["brick"]["fixed_nonzero_body"],True)
        self.assertEqual(r["brick"]["consistent"],False)
        self.assertEqual(r["classification"],"ambiguous")
    def test_ha_open_evidence_only(self):
        _,r=run([(0,10,13,9,12),(60,11,15,10,13),(120,12,15,11,14),(180,13,16,12,15)])
        self.assertEqual(r["classification"],"ha_open_recurrence_candidate")
        self.assertEqual(r["ha"]["open_recurrence_matches"],3);self.assertIsNone(r["ha"]["reference_formula_matches"])
    def test_ha_reference(self):
        _,r=run([(0,10,13,9,12,11,13,9,15-0), (60,11,15,10,13,13,15,10,14),
                 (120,12,15,11,14,15,15,11,15), (180,13,16,12,15,16,16,12,16)],
                ("raw_open","raw_high","raw_low","raw_close"))
        # First supplied raw close is outside high, so refuse the malformed reference.
        self.assertEqual(r["error"],"ohlc_range")
        _,r=run([(0,10,14,10,12,12,14,10,12),(60,11,15,10,13,13,15,10,14),
                 (120,12,15,11,14,15,15,11,15),(180,13,16,12,15,16,16,12,16)],
                ("raw_open","raw_high","raw_low","raw_close"))
        self.assertEqual(r["classification"],"ha_reference_consistent")
        self.assertEqual(r["ha"]["reference_formula_matches"],4)
    def test_reference_conflict(self):
        _,r=run([(0,10,14,10,12,12,14,10,12),(60,11,15,10,13,13,15,10,14),
                 (120,12,15,11,14,15,15,11,15),(180,13,17,12,15,16,16,12,16)],
                ("raw_open","raw_high","raw_low","raw_close"))
        self.assertEqual(r["classification"],"ambiguous")
        self.assertEqual(r["ha"]["reference_formula_matches"],3)
    def test_blank_profile_and_footprint(self):
        _,r=run([(0,1,2,0,2,"","", "1"),(60,2,3,1,1," ","","")],("MP POC","MP VAH","bid_volume"))
        self.assertEqual(r["columns"]["profile"]["mp poc"],{"blank":2,"nonblank":0})
        self.assertEqual(r["columns"]["footprint"]["bid volume"],{"blank":1,"nonblank":1})
        self.assertFalse(r["columns"]["footprint_ladder_verified"])
        self.assertEqual(r["classification"],"ambiguous")
    def test_cadence_duplicates_and_reverse(self):
        _,r=run([(0,1,2,0,2),(1,2,3,1,1),(0,1,3,0,3),(4,3,4,2,4)])
        self.assertEqual(r["timestamps"]["duplicate_observations"],1)
        self.assertEqual(r["timestamps"]["negative_transitions"],1)
        self.assertIsNone(r["timestamps"]["cadence_us"])
        self.assertEqual(r["classification"],"ambiguous")
    def test_timestamp_units_and_iso(self):
        base=[(0,1,2,0,2),(1,2,3,1,1),(2,1,3,0,3),(3,3,4,2,4)]
        _,r=run(base,unit="milliseconds")
        self.assertEqual(r["timestamps"]["cadence_us"],1000)
        iso=[("2024-01-01T00:00:00Z",*base[0][1:]),("2023-12-31T19:00:01-05:00",*base[1][1:]),
             ("2024-01-01T00:00:02.500000Z",*base[2][1:]),("2024-01-01T00:00:03Z",*base[3][1:])]
        _,r=run(iso,unit="iso")
        self.assertFalse(r["timestamps"]["regular"]);self.assertIsNone(r["timestamps"]["cadence_us"])
    def test_refusals(self):
        samples=[(b"time,open,high,low,close\n1,2,1,0,2\n","ohlc_range"),
                 (b"time,open,high,low,close\n1,2,3,0,NaN\n","price"),
                 (b"time,open,high,low,close\nnope,2,3,0,2\n","timestamp"),
                 (b"time,open,high,low,close\n1,2,3,0\n","row_width"),
                 (b"time,timestamp,open,high,low,close\n","headers"),
                 (b"time,open,high,low,close,raw_open\n","headers"),
                 (b"time,open,high,low,close\n","empty"),
                 (b"\xff","encoding")]
        for data,error in samples:
            with self.subTest(error=error):
                status,r=call(data);self.assertEqual(status,2);self.assertEqual(r["error"],error)
    def test_trivial_ha_is_not_proven(self):
        _,r=run([(0,5,5,5,5),(1,5,5,5,5),(2,5,5,5,5),(3,5,5,5,5)])
        self.assertFalse(r["ha"]["open_recurrence_consistent"])
        self.assertEqual(r["ha"]["informative_transitions"],0)
        self.assertEqual(r["classification"],"ambiguous")
    def test_invalid_iso_offset(self):
        status,r=run([("2024-01-01T00:00:00+00:99",1,2,0,2)],unit="iso")
        self.assertEqual((status,r["error"]),(2,"timestamp"))
    def test_blank_and_absent_distinguished(self):
        _,r=run([(0,1,2,0,2,""),(1,2,3,1,1,"")],("delta",))
        self.assertFalse(r["columns"]["profile_columns_present"])
        self.assertTrue(r["columns"]["footprint_columns_present"])
        self.assertEqual(r["columns"]["footprint"]["delta"],{"blank":2,"nonblank":0})
    def test_saved_sample_replay(self):
        status,result=call((HERE/"synthetic_bricks.csv").read_bytes())
        self.assertEqual(status,0)
        self.assertEqual(result,json.loads((HERE/"expected_bricks.json").read_text()))
    def test_exact_decimal_and_irregular_timestamp(self):
        _,r=run([(0,"0.1","0.2","0.1","0.2"),(1,"0.2","0.3","0.2","0.3"),
                 (4,"0.2","0.2","0.1","0.1"),(10,"0.1","0.1","0.0","0.0")])
        self.assertEqual(r["classification"],"fixed_brick_candidate")
        self.assertEqual(r["brick"]["body_size"],"0.1")
        self.assertIsNone(r["timestamps"]["cadence_us"])
    def test_bounds(self):
        status,r=call(b"x"*1048577)
        self.assertEqual((status,r["error"]),(2,"input_limit"))
        data=b"time,open,high,low,close\n"+b"0,1,2,0,2\n"*10000
        status,r=call(data);self.assertEqual((status,r["rows"]),(0,10000))
        data+=b"0,1,2,0,2\n"
        status,r=call(data);self.assertEqual((status,r["error"]),(2,"row_limit"))
if __name__=="__main__": unittest.main()
