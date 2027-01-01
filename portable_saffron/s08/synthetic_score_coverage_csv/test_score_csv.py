import csv,io,json,unittest
from pathlib import Path
from score_csv import grid,export,verify
def sample():return json.loads(Path("example.json").read_text())
class Tests(unittest.TestCase):
    def test_example(self):
        a=sample();g=grid(a);self.assertEqual(len(g),27)
        by={r["id"]:r for r in csv.DictReader(io.StringIO(export(a),newline="")) if r["kind"]=="item"}
        self.assertEqual(by["b"]["earned_json"],"json:0");self.assertEqual(by["b"]["percent_exact"],"0")
        self.assertEqual(by["c"]["earned_json"],"json:null");self.assertEqual(by["d"]["earned_type"],"missing")
        self.assertEqual(by["e"]["earned_json"],'json:""');self.assertEqual(by["f"]["earned_type"],"absent")
        self.assertEqual(by["f"]["percent_exact"],"");self.assertTrue(verify(a,export(a)))
    def test_max_and_unicode(self):
        a={"items":[{"id":f"i{i:03}","maximum":10,"weight":i+1} for i in range(500)],"observations":[{"id":f"i{i:03}","earned":0 if i%2 else "雪,e\u0301🙂\r\n\"x\""} for i in range(500)],"threshold_percent":"70","places":2,"mode":"half_even"}
        self.assertEqual(len(grid(a)),521);s=export(a);self.assertIn("\r\n",s);self.assertTrue(verify(a,s));a["items"].reverse();a["observations"].reverse();self.assertEqual(s,export(a))
    def test_refuse(self):
        a=sample();s=export(a)
        self.assertFalse(verify(a,s.replace("json:0","json:1",1)));self.assertFalse(verify(a,s.replace("\r\n","\n")));self.assertFalse(verify(a,s+"\r\n"))
        a["observations"].append(a["observations"][0])
        with self.assertRaises(ValueError):export(a)
if __name__=="__main__":unittest.main()
