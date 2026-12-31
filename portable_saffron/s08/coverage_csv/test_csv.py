import csv,io,json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("coverage_csv.py")
def fixture(ids=None):
    return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":3,"covered_days":2,"overlap_days":0,"uncovered_days":1,
        "segments":[{"start":"2024-02-28","end":"2024-03-01","days":2,"ids":ids or ["a"]},{"start":"2024-03-01","end":"2024-03-02","days":1,"ids":[]}],
        "convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
def run(x):
    return subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps(x).encode(),capture_output=True)
class CoverageCSV(unittest.TestCase):
    def refuse(self,x):
        r=run(x);self.assertEqual((r.returncode,r.stdout),(2,b""));self.assertTrue(r.stderr.startswith(b"Invalid input:"))
    def test_exact(self):
        r=run(fixture())
        self.assertEqual(r.returncode,0)
        rows=list(csv.reader(io.StringIO(r.stdout.decode(),newline="")))
        self.assertEqual(rows,[["start","end","days","active_ids_json","source_input_sha256"],["2024-02-28","2024-03-01","2",'["a"]',"a"*64],["2024-03-01","2024-03-02","1","[]","a"*64]])
        self.assertEqual(r.stdout.count(b"\r\n"),3)
    def test_inert_roundtrip(self):
        ids=['=1+1','Café, "word"\r\nnext']
        x=fixture(ids);x["overlap_days"]=2
        r=run(x);self.assertEqual(r.returncode,0)
        row=list(csv.DictReader(io.StringIO(r.stdout.decode(),newline="")))[0]
        self.assertTrue(row["active_ids_json"].startswith("["))
        self.assertEqual(json.loads(row["active_ids_json"]),ids)
    def test_wrong_counts(self):
        x=fixture();x["covered_days"]=3
        self.refuse(x)
    def test_gap(self):
        x=fixture();x["segments"][1]["start"]="2024-03-02";x["segments"][1]["end"]="2024-03-03"
        self.refuse(x)
    def test_wrong_duration(self):
        x=fixture();x["segments"][0]["days"]=1
        self.refuse(x)
    def test_bad_ids(self):
        x=fixture(["b","a"]);self.refuse(x)
        x=fixture(["a","a"]);self.refuse(x)
    def test_bool_count(self):
        x=fixture();x["overlap_days"]=False;self.refuse(x)
    def test_bad_digest(self):
        x=fixture();x["input_sha256"]="abc";self.refuse(x)
if __name__=="__main__":unittest.main()
