import csv,io,json,unittest,hashlib
from pathlib import Path
from study_admission import inspect_runs
from admission_csv import export_csv,verify_csv
def parse(s):return list(csv.DictReader(io.StringIO(s,newline=""),strict=True))
class CsvTests(unittest.TestCase):
 def test_example(self):
  a=json.loads(Path("example.json").read_text());s=export_csv(a);r=parse(s)
  self.assertEqual(len(r),33);self.assertEqual(len(r[0]),11)
  meta={x["key"]:x["value"] for x in r if x["kind"]=="s:meta"};rows={x["id"]:x for x in r if x["kind"]=="s:record"}
  self.assertEqual(meta["s:eligible_fraction"],"s:1/5"); self.assertEqual(meta["s:all_ready"],"b:false")
  self.assertEqual(rows["s:A"]["eligible"],"b:true");self.assertEqual(rows["s:B"]["before_state"],"s:reported_null"); self.assertEqual(rows["s:B"]["after_codepoints"],"i:0")
  self.assertEqual(rows["s:D"]["after_sha256"],"n:");self.assertEqual(rows["s:E"]["before_state"],"s:not_supplied")
  self.assertNotIn("1.0000000000000001",s);self.assertTrue(s.endswith("\r\n"));self.assertEqual(s.count("\r\n"),34);self.assertTrue(verify_csv(a,s))
  self.assertEqual(s,export_csv({k:list(reversed(v)) for k,v in a.items()}))
 def test_max_and_empty(self):
  a={"before":[{"id":f"A{i:03}","value":"0"} for i in range(500)],"after":[{"id":f"B{i:03}","value":"-1e9"} for i in range(500)]}
  s=export_csv(a);r=parse(s);self.assertEqual(len(r),1028);self.assertTrue(all(len(x)==11 for x in r));self.assertEqual(sum(x["eligible"]=="b:false" for x in r),1000)
  self.assertEqual(len(parse(export_csv({"before":[],"after":[]}))),28)
  self.assertIn("s:eligible_fraction,n:",export_csv({"before":[],"after":[]}))
 def test_refusals(self):
  a=json.loads(Path("example.json").read_text());s=export_csv(a)
  for bad in [s.replace("s:1/5","s:1/4"),s.replace("\r\n","\n"),s+" ",None]:
   with self.assertRaises(ValueError):verify_csv(a,bad)
  with self.assertRaises(ValueError):export_csv({"before":[{"id":"=formula"}],"after":[]})
if __name__=="__main__":unittest.main()
