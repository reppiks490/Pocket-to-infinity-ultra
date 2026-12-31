import unittest,json
from html.parser import HTMLParser
from pathlib import Path
from roadmap_observation import observe,STATES
from render_roadmap import render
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
  h=render(a);self.assertEqual(h,render(a));p=Reader();p.feed(h);r=observe(a);q=r["summary"]
  def v(x):return "—" if x is None else str(x)
  keys=["id","title","owner","planned_start","planned_finish","planned_days","model_wait_days","state","reported_days","variance_days"]
  self.assertEqual(p.tables["tasks"][1:],[[v(t[k]) for k in keys] for t in r["tasks"]])
  fields=["tasks","observed_tasks","coverage_fraction","planned_days_all","planned_days_matched","reported_days","variance_days"]
  self.assertEqual(p.tables["groups"][1:],[[g["owner_key"],*[v(g["summary"][k]) for k in fields]] for g in r["owner_groups"]])
  self.assertEqual(p.tables["states"][1:],[[state,str(q["states"][state])] for state in STATES]);self.assertIn("not actual completion",h);return h
 def test_example(self):
  a=json.loads(Path("example.json").read_text());a["plan"]["tasks"][0]["title"]='<script>é & "🐸"</script>';h=self.check(a);self.assertNotIn("<script>",h);self.assertIn("&lt;script&gt;",h);self.assertIn("2/3",h)
 def test_max(self):
  a={"plan":{"start":"2026-12-28","holidays":[],"tasks":[{"id":f"T{i:02}","title":"Task","owner":f"Owner {i:02}","days":1,"depends":[]} for i in range(40)]},"observations":[]};self.check(a)
 def test_refuse(self):
  for a in [None,{"plan":{},"observations":[]}]:
   with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
