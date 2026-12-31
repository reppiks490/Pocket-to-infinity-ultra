import unittest,json
from html.parser import HTMLParser
from pathlib import Path
from unit_coverage import inspect_pairs,PAIR_STATES,SIDE_STATES
from render_unit_coverage import render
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
  h=render(a);self.assertEqual(h,render(a));p=Reader();p.feed(h);r=inspect_pairs(a);s=r["summary"]
  def v(x):return "—" if x is None else str(x)
  keys=["id","before_state","after_state","before_exact","after_exact","before_decimal","after_decimal","delta_exact","pair_state"]
  self.assertEqual(p.tables["pairs"][1:],[[v(x[k]) for k in keys] for x in r["rows"]])
  self.assertEqual(p.tables["pair-states"][1:],[[k,str(s["pair_states"][k])] for k in PAIR_STATES])
  self.assertEqual(p.tables["side-states"][1:],[[k,str(s["before_states"][k]),str(s["after_states"][k])] for k in SIDE_STATES])
  self.assertIn("no automatic rounding",h);return h
 def test_example(self):
  a=json.loads(Path("example.json").read_text());h=self.check(a);self.assertIn("5/9",h);self.assertIn("1/4",h);self.assertIn("1/2",h)
 def test_max_empty(self):
  self.check({"dimension":"length","pairs":[{"id":f"R{i:03}","before":{"value":"1","unit":"in"},"after":{"value":"25.4","unit":"mm"}} for i in range(500)]});self.check({"dimension":"length","pairs":[]})
 def test_refuse(self):
  for a in [None,{"dimension":"length","pairs":[{"id":"<script>"}]}]:
   with self.assertRaises(ValueError):render(a)
if __name__=="__main__":unittest.main()
