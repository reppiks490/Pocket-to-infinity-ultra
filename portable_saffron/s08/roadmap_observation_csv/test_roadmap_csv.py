import unittest,csv,io,json
from pathlib import Path
from roadmap_csv import export_csv,verify_csv
def rows(s):return list(csv.DictReader(io.StringIO(s,newline=""),strict=True))
def task(i,title,owner):return {"id":i,"title":title,"owner":owner,"days":1,"depends":[]}
class TestCsv(unittest.TestCase):
 def test_sample(self):
  a=json.loads(Path("example.json").read_text());s=export_csv(a);r=rows(s);self.assertEqual(len(r),48);self.assertEqual(len(r[0]),14)
  meta={x["key"]:x["value"] for x in r if x["kind"]=="s:meta"};self.assertEqual(meta["s:coverage_fraction"],"s:2/3");self.assertEqual(meta["s:variance_days"],"i:0")
  tasks={x["id"]:x for x in r if x["kind"]=="s:task"}
  self.assertEqual(tasks["s:A"]["reported_days"],"i:0");self.assertEqual(tasks["s:C"]["reported_days"],"n:")
  self.assertTrue(verify_csv(a,s));self.assertEqual(s,export_csv(dict(a,observations=list(reversed(a["observations"])),plan=dict(a["plan"],tasks=list(reversed(a["plan"]["tasks"]))))))
 def test_max_literal(self):
  a={"plan":{"start":"2026-12-28","holidays":[],"tasks":[task(f"T{i:02}",'=title, "é" 🐸' if i==0 else "Task",f"Owner {i:02}") for i in range(40)]},"observations":[]}
  s=export_csv(a);r=rows(s);self.assertEqual(len(r),579);self.assertEqual(r[-40]["title"],'s:=title, "é" 🐸');self.assertEqual(s.count("\r\n"),580);self.assertTrue(all(len(x)==14 for x in r))
 def test_refuse(self):
  a=json.loads(Path("example.json").read_text());s=export_csv(a)
  for bad in [s.replace("s:2/3","s:1"),s.replace("\r\n","\n"),s+" ",None]:
   with self.assertRaises(ValueError):verify_csv(a,bad)
  with self.assertRaises(ValueError):export_csv({})
if __name__=="__main__":unittest.main()
