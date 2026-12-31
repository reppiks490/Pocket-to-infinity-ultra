import json,subprocess,sys,unittest
from pathlib import Path
from datetime import date,timedelta
SCRIPT=Path(__file__).with_name("compact_coverage.py")
CONV="start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"
def fixture(ids=None):
    return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":1,"covered_days":1,"overlap_days":0,"uncovered_days":0,"segments":[{"start":"2024-01-01","end":"2024-01-02","days":1,"ids":ids or ["🙂"]}],"convention":CONV}
def run(raw):
    return subprocess.run([sys.executable,str(SCRIPT)],input=raw,capture_output=True)
def enc(x):return json.dumps(x,ensure_ascii=True,indent=2,sort_keys=True).encode()
def busy(n):
    start=date(2024,1,1);segments=[];covered=overlap=0
    for i in range(2*n):
        ids=[f"id{j:02d}"+"🙂"*124 for j in range(n) if j<=i<j+n]
        covered+=bool(ids);overlap+=len(ids)>1
        segments.append({"start":(start+timedelta(days=i)).isoformat(),"end":(start+timedelta(days=i+1)).isoformat(),"days":1,"ids":ids})
    a=fixture();a.update(days=2*n,covered_days=covered,overlap_days=overlap,uncovered_days=2*n-covered,segments=segments)
    return a
class Compact(unittest.TestCase):
    def refuse(self,raw):
        p=run(raw);self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertTrue(p.stderr.startswith(b"Invalid input:"))
    def test_unicode(self):
        a=fixture(["Café🙂"]);p=run(enc(a));self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),a);self.assertIn("🙂".encode(),p.stdout)
    def test_escape_expansion(self):
        a=busy(16);raw=enc(a);self.assertGreater(len(raw),262144);p=run(raw)
        self.assertEqual(p.returncode,0);self.assertLessEqual(len(p.stdout),262144);self.assertEqual(json.loads(p.stdout),a)
    def test_output_limit(self):
        self.refuse(enc(busy(24)))
    def test_bool_count(self):
        a=fixture();a["covered_days"]=True;self.refuse(enc(a))
    def test_extra_field(self):
        a=fixture();a["extra"]=1;self.refuse(enc(a))
    def test_inconsistent_duration(self):
        a=fixture();a["segments"][0]["days"]=2;self.refuse(enc(a))
    def test_duplicate_key(self):
        self.refuse(b'{"schema":"x","schema":"y"}')
    def test_wrong_input_digest(self):
        a=fixture();a["input_sha256"]="x";self.refuse(enc(a))
    def topology(self,seq):
        start=date(2024,1,1);a=fixture()
        segments=[{"start":(start+timedelta(days=i)).isoformat(),"end":(start+timedelta(days=i+1)).isoformat(),"days":1,"ids":ids} for i,ids in enumerate(seq)]
        covered=sum(bool(ids) for ids in seq)
        a.update(days=len(seq),covered_days=covered,overlap_days=sum(len(ids)>1 for ids in seq),uncovered_days=len(seq)-covered,segments=segments)
        return a
    def test_reappearing_id(self):
        self.refuse(enc(self.topology([["a"],[],["a"]])))
    def test_too_many_distinct_ids(self):
        self.refuse(enc(self.topology([[f"id{i:02d}"] for i in range(65)])))
    def test_continuous_membership_with_other_ids_changing(self):
        a=self.topology([[],["a"],["a","b"],["a","c"],["c"],[]]);p=run(enc(a))
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),a)
    def test_exactly_64_distinct_ids(self):
        a=self.topology([[f"id{i:02d}"] for i in range(64)]);p=run(enc(a))
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),a)
if __name__=="__main__":unittest.main()
