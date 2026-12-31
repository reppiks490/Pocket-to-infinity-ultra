import unittest,csv,io,json
from pathlib import Path
from unit_csv import export_csv,verify_csv
def rows(s):return list(csv.DictReader(io.StringIO(s,newline=""),strict=True))
class TestCsv(unittest.TestCase):
 def test_example(self):
  a=json.loads(Path("example.json").read_text());s=export_csv(a);r=rows(s);self.assertEqual((len(r),len(r[0])),(31,12))
  meta={x["key"]:x["value"] for x in r if x["kind"]=="s:meta"};p={x["id"]:x for x in r if x["kind"]=="s:pair"}
  self.assertEqual(meta["s:comparable_fraction"],"s:1/2");self.assertEqual(meta["s:decimal_eligible_fraction"],"s:1/4")
  self.assertEqual(p["s:A"]["delta_exact"],"s:5/9");self.assertEqual(p["s:A"]["after_decimal"],"n:");self.assertEqual(p["s:B"]["delta_exact"],"s:0");self.assertEqual(p["s:C"]["delta_exact"],"n:")
  self.assertTrue(verify_csv(a,s));self.assertEqual(s,export_csv(dict(a,pairs=list(reversed(a["pairs"])))))
 def test_max_empty(self):
  a={"dimension":"length","pairs":[{"id":f"R{i:03}","before":{"value":"1","unit":"in"},"after":{"value":"25.4","unit":"mm"}} for i in range(500)]}
  s=export_csv(a);r=rows(s);self.assertEqual(len(r),527);self.assertEqual(s.count("\r\n"),528);self.assertTrue(all(len(x)==12 for x in r));self.assertEqual(len(rows(export_csv({"dimension":"length","pairs":[]}))),27)
 def test_refuse(self):
  a=json.loads(Path("example.json").read_text());s=export_csv(a)
  for bad in [s.replace("s:1/2","s:1"),s.replace("\r\n","\n"),s+" ",None]:
   with self.assertRaises(ValueError):verify_csv(a,bad)
  with self.assertRaises(ValueError):export_csv({"dimension":"length","pairs":[{"id":"=formula"}]})
if __name__=="__main__":unittest.main()
