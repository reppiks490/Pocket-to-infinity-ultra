import unittest,json
from html.parser import HTMLParser
from pathlib import Path
from study_admission import inspect_runs,STATES
from render_admission import render
class Reader(HTMLParser):
 def __init__(self):super().__init__();self.tables={};self.table=None;self.cell=None;self.row=None
 def handle_starttag(self,t,a):
  if t=="table":self.table=dict(a)["id"];self.tables[self.table]=[]
  if self.table and t=="tr":self.row=[]
  if self.table and t in ("td","th"):self.cell=""
 def handle_data(self,d):
  if self.cell is not None:self.cell+=d
 def handle_endtag(self,t):
  if self.table and t in ("td","th"):self.row.append(self.cell);self.cell=None
  if self.table and t=="tr":self.tables[self.table].append(self.row)
  if t=="table":self.table=None
class Report(unittest.TestCase):
 def check(self,a):
  h=render(a);self.assertEqual(h,render(a));p=Reader();p.feed(h);r=inspect_runs(a);s=r["summary"]
  def v(x):return "—" if x is None else str(x)
  e=[[x["id"],x["before"]["state"],v(x["before"]["value_sha256"]),v(x["before"]["codepoints"]),x["after"]["state"],v(x["after"]["value_sha256"]),v(x["after"]["codepoints"]),"Yes" if x["eligible"] else "No"] for x in r["rows"]]
  self.assertEqual(p.tables["records"][1:],e)
  self.assertEqual(p.tables["counts"][1:],[[state,str(s["before"][state]),str(s["after"][state])] for state in STATES]);self.assertIn("not native readiness",h);return h
 def test_example(self):
  a=json.loads(Path("example.json").read_text());h=self.check(a);self.assertNotIn("1.0000000000000001",h);self.assertIn("1/5",h)
 def test_max_empty(self):
  self.check({"before":[{"id":f"A{i:03}","value":"0"} for i in range(500)],"after":[{"id":f"B{i:03}","value":"é"} for i in range(500)]});self.check({"before":[],"after":[]})
 def test_refuse(self):
  for a in [None,{"before":[{"id":"<script>"}],"after":[]}]:
   with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
