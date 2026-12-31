import csv,io,json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("coverage_import.py")
HEADER=["start","end","days","active_ids_json","source_input_sha256"]
def fixture(rows=None,header=None):
    b=io.StringIO(newline="");w=csv.writer(b,lineterminator="\r\n");w.writerow(header or HEADER)
    w.writerows(rows or [["2024-02-28","2024-03-01","2",'["a"]',"a"*64],["2024-03-01","2024-03-02","1","[]","a"*64]])
    return b.getvalue().encode()
def run(b):return subprocess.run([sys.executable,str(SCRIPT)],input=b,capture_output=True)
class Import(unittest.TestCase):
    def refuse(self,b):
        r=run(b);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"");self.assertTrue(r.stderr.startswith(b"Invalid input:"))
    def test_roundtrip(self):
        r=run(fixture());self.assertEqual(r.returncode,0);x=json.loads(r.stdout)
        self.assertEqual((x["days"],x["covered_days"],x["uncovered_days"],x["overlap_days"]),(3,2,1,0))
        self.assertEqual(x["segments"][0]["ids"],["a"])
        self.assertEqual(x["input_sha256"],"a"*64)
    def test_mixed_ids(self):
        ids=['=1+1','Café, "quote"\r\nline']
        r=run(fixture([["2024-02-28","2024-03-01","2",json.dumps(ids,ensure_ascii=False),"a"*64]]))
        self.assertEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout)["segments"][0]["ids"],ids)
    def test_header(self):
        self.refuse(fixture(header=["end","start","days","active_ids_json","source_input_sha256"]))
    def test_digest_drift(self):
        self.refuse(fixture([["2024-02-28","2024-03-01","2",'["a"]',"a"*64],["2024-03-01","2024-03-02","1","[]","b"*64]]))
    def test_typed_refusal(self):
        for value in ["", "null", "true", '["a",true]', '["a","a"]']:
            with self.subTest(value=value):
                self.refuse(fixture([["2024-02-28","2024-03-01","2",value,"a"*64]]))
    def test_duration_and_gap(self):
        self.refuse(fixture([["2024-02-28","2024-03-01","1","[]","a"*64]]))
        self.refuse(fixture([["2024-02-28","2024-03-01","2",'["a"]',"a"*64],["2024-03-02","2024-03-03","1","[]","a"*64]]))
    def test_bad_count(self):
        self.refuse(fixture([["2024-02-28","2024-03-01","02","[]","a"*64]]))
    def test_extra_field(self):
        self.refuse(fixture([["2024-02-28","2024-03-01","2","[]","a"*64,"extra"]]))
if __name__=="__main__":unittest.main()
