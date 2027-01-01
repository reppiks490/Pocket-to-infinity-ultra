import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from poly_csv import export
from poly_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('known_subset: 2 queries',h);self.assertIn('outside_declared_nodes',h)
 def test_max(self):
  d={'points':[{'x':str(i),'y':str(i**11)} for i in range(12)],'queries':['1/2']*64};h=self.check(d);self.assertEqual(h.count('data-query='),64);self.assertIn('complete: 64 queries',h)
 def test_literal(self):
  d={'points':[{'x':'<b>💡</b>','y':None},{}],'queries':['0']};h=self.check(d);self.assertNotIn('<b>💡</b>',h);self.assertIn('unavailable: 1 queries',h)
  with self.assertRaises(ValueError):render({'points':[{}]*13,'queries':[]})
