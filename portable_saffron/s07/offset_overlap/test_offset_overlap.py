import json,subprocess,sys,unittest
from pathlib import Path
SCRIPT=Path(__file__).with_name("offset_overlap.py")
def run(a,b):
    p=subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"a":{"start":a[0],"end":a[1]},"b":{"start":b[0],"end":b[1]}}).encode(),capture_output=True)
    return p.returncode,json.loads(p.stdout)
class OffsetOverlap(unittest.TestCase):
    def test_spring(self):
        rc,x=run(("2024-03-10T00:00:00-06:00","2024-03-11T00:00:00-05:00"),("2024-03-10T06:00:00Z","2024-03-11T05:00:00Z"))
        self.assertEqual(rc,0);self.assertEqual(x["a"]["elapsed_seconds"],82800)
        self.assertEqual(x["a"]["wall_label_difference_seconds"],86400)
        self.assertEqual(x["intersection_seconds"],82800)
    def test_fall(self):
        _,x=run(("2024-11-03T00:00:00-05:00","2024-11-04T00:00:00-06:00"),("2024-11-03T06:00:00Z","2024-11-03T08:00:00Z"))
        self.assertEqual(x["a"]["elapsed_seconds"],90000)
        self.assertEqual(x["intersection_seconds"],7200)
    def test_same_wall_different_offsets(self):
        _,x=run(("2024-11-03T01:00:00-05:00","2024-11-03T01:00:00-06:00"),("2024-11-03T06:30:00Z","2024-11-03T07:30:00Z"))
        self.assertEqual(x["a"]["wall_label_difference_seconds"],0)
        self.assertEqual(x["a"]["elapsed_seconds"],3600)
        self.assertEqual(x["intersection_seconds"],1800)
    def test_touching(self):
        _,x=run(("2024-01-01T00:00:00Z","2024-01-01T01:00:00Z"),("2024-01-01T02:00:00+01:00","2024-01-01T03:00:00+01:00"))
        self.assertEqual(x["intersection_seconds"],0);self.assertIsNone(x["intersection"])
    def test_cross_midnight(self):
        _,x=run(("2024-12-31T23:00:00+02:00","2025-01-01T01:00:00+02:00"),("2024-12-31T22:00:00Z","2025-01-01T00:00:00Z"))
        self.assertEqual(x["intersection_seconds"],3600)
    def test_naive_or_unknown(self):
        b=("2024-01-01T00:00:00Z","2024-01-01T01:00:00Z")
        self.assertEqual(run(("2024-01-01T00:00:00","2024-01-01T01:00:00Z"),b)[0],2)
        self.assertEqual(run(("2024-01-01T00:00:00-00:00","2024-01-01T01:00:00Z"),b)[0],2)
    def test_invalid_offset(self):
        b=("2024-01-01T00:00:00Z","2024-01-01T01:00:00Z")
        self.assertEqual(run(("2024-01-01T00:00:00+14:01","2024-01-01T01:00:00Z"),b)[0],2)
    def test_reverse(self):
        b=("2024-01-01T00:00:00Z","2024-01-01T01:00:00Z")
        self.assertEqual(run(("2024-01-01T00:00:00-02:00","2024-01-01T01:00:00Z"),b)[0],2)
if __name__=="__main__":unittest.main()
