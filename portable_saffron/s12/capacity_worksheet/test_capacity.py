import datetime as dt,hashlib,json,pathlib,subprocess,sys,unittest
ROOT=pathlib.Path(__file__).parent
CONV="start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"
def payload(seq):
    start=dt.date(2024,1,1)
    day=lambda i:(start+dt.timedelta(days=i)).isoformat()
    rows=[{"start":day(i),"end":day(i+1),"days":1,"ids":ids} for i,ids in enumerate(seq)]
    covered=sum(bool(ids) for ids in seq)
    return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":len(rows),"covered_days":covered,"overlap_days":sum(len(ids)>1 for ids in seq),"uncovered_days":len(rows)-covered,"segments":rows,"convention":CONV}
def run(x):
    return subprocess.run([sys.executable,"-B",str(ROOT/"capacity_worksheet.py")],input=json.dumps(x).encode(),capture_output=True)
class Capacity(unittest.TestCase):
    def good(self,x):
        p=run(x);self.assertEqual(p.returncode,0,p.stderr.decode());return json.loads(p.stdout)
    def refused(self,x):
        p=run(x);self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertIn(b"Invalid input:",p.stderr)
    def test_overlap_distinct_denominators(self):
        x=payload([[],["a"],["a","b"],["b"]]);d=self.good(x)
        self.assertEqual(d["assignment_days"],4);self.assertEqual(d["covered_fraction"],"3/4")
        self.assertEqual(d["average_active_all"],"1");self.assertEqual(d["average_active_covered"],"4/3")
        self.assertEqual(d["peak_active"],2);self.assertEqual(d["per_id_days"],[{"id":"a","days":2},{"id":"b","days":2}])
        self.assertEqual(d["active_day_histogram"],[{"active":0,"days":1},{"active":1,"days":2},{"active":2,"days":1}])
        self.assertEqual(d["receipt_sha256"],hashlib.sha256(json.dumps(x).encode()).hexdigest())
    def test_zero_coverage(self):
        d=self.good(payload([[]]));self.assertIsNone(d["average_active_covered"]);self.assertEqual(d["average_active_all"],"0")
        self.assertEqual(d["per_id_days"],[]);self.assertEqual(d["peak_active"],0)
    def test_maximum_topology(self):
        seq=[[] if i%2==0 else [f"ID-{i//2:02d}-é🙂"] for i in range(129)];d=self.good(payload(seq))
        self.assertEqual(d["assignment_days"],64);self.assertEqual(d["covered_fraction"],"64/129")
        self.assertEqual(len(d["per_id_days"]),64);self.assertEqual(d["average_active_covered"],"1")
    def test_reappearing_id(self):self.refused(payload([["a"],[],["a"]]))
    def test_wrong_summary(self):
        x=payload([["a"]]);x["covered_days"]=0;self.refused(x)
    def test_refuse_boolean_count(self):
        x=payload([["a"]]);x["days"]=True;self.refused(x)
if __name__=="__main__":unittest.main()
