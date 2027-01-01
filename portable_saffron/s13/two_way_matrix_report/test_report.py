import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from matrix_csv import export
from matrix_report import render
class Table(HTMLParser):
 def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None
 def handle_starttag(self,t,a):
  if t=='tr':self.row=[]
  if t in ('td','th'):self.cell=''
 def handle_data(self,d):
  if self.cell is not None:self.cell+=d
 def handle_endtag(self,t):
  if t in ('td','th'):self.row.append(self.cell);self.cell=None
  if t=='tr':self.rows.append(self.row);self.row=None
class Test(unittest.TestCase):
 def check(self,d):
  h=render(d);p=Table();p.feed(h);self.assertEqual(p.rows,list(csv.reader(io.StringIO(export(d),newline=''))));self.assertNotIn('<script',h);return h
 def test_sample(self):
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('unknown_incomplete: 2 by 2 cells',h);self.assertIn('data-code="R"',h);self.assertIn('data-code="?"',h)
 def test_max(self):
  d={'columns':8,'rows':[{str(i):'1/2'for i in range(8)}for _ in range(8)],'row_targets':['4']*8,'column_targets':['4']*8};h=self.check(d);self.assertEqual(h.count('data-cell='),64);self.assertIn('feasible: 8 by 8 cells',h)
 def test_literal(self):
  d={'columns':2,'rows':[{'0':'<b>💡</b>','1':'0'}],'row_targets':['0'],'column_targets':['0','0']};h=self.check(d);self.assertNotIn('<b>💡</b>',h)
  b={'columns':2,'rows':[{'0':'1/2','1':'0'},{'0':'0','1':'1/2'}],'row_targets':['1','0'],'column_targets':['0','1']};h=self.check(b);self.assertIn('infeasible: 2 by 2 cells',h);self.assertEqual(h.count('data-code="R"'),4)
  with self.assertRaises(ValueError):render({**d,'columns':9})
