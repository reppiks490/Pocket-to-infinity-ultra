import json,sys,subprocess,unittest
from pathlib import Path
from datetime import date,timedelta
ROOT=Path(__file__).resolve().parent
def run(raw):return subprocess.run([sys.executable,str(ROOT/"roundtrip_csv.py")],input=raw,capture_output=True)
def fixture(k):
    # Synthetic canonical active sets from 24 distinct single intervals.
    origin=date(2024,1,1)
    def day(i):return (origin+timedelta(days=i)).isoformat()
    ids=[f"id{i:02d}"+"🙂"*k for i in range(24)]
    seg=[];covered=overlap=0
    for i in range(48):
        active=[n for j,n in enumerate(ids) if j<=i<j+24]
        covered+=bool(active);overlap+=len(active)>1
        seg.append({"start":day(i),"end":day(i+1),"days":1,"ids":active})
    return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":48,"covered_days":covered,"overlap_days":overlap,"uncovered_days":48-covered,"segments":seg,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
def enc(a):return json.dumps(a,ensure_ascii=True,indent=2,sort_keys=True).encode()
class Roundtrip(unittest.TestCase):
    def good(self,a):
        p=run(enc(a));self.assertEqual(p.returncode,0,p.stderr)
        q=subprocess.run([sys.executable,str(ROOT/"coverage_import.py")],input=p.stdout,capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(json.loads(q.stdout),a)
        return p.stdout
    def bad(self,a,why):
        p=run(enc(a));self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertIn(why,p.stderr.decode())
    def test_unicode_near_cap(self):self.assertEqual(len(self.good(fixture(109))),260883)
    def test_csv_expansion_refused(self):self.bad(fixture(110),"CSV exceeds")
    def test_compaction_cap_refused(self):self.bad(fixture(111),"compact output exceeds")
    def test_source_topology_refused(self):
        a=fixture(1);a["segments"][47]["ids"]=[a["segments"][0]["ids"][0]]
        a["covered_days"]+=1;a["uncovered_days"]-=1
        self.bad(a,"reappears")
    def test_sample(self):
        a=json.loads((ROOT/"example-input.json").read_bytes())
        self.assertEqual(self.good(a),(ROOT/"example-output.csv").read_bytes())
if __name__=="__main__":unittest.main()
