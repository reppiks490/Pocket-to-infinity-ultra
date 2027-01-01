import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from rank_csv import export
from rank_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('Known 1 of 6 declared pairs',h);self.assertIn('known_subset',h);self.assertIn('data-count="1"',h)
 def test_max(self):
  d={'items':[dict(id=str(i),left=str(10**18+i),right=str(-i))for i in range(64)]};h=self.check(d);self.assertEqual(h.count('data-class='),5);self.assertIn('Known 2016 of 2016 declared pairs',h)
 def test_literal(self):
  h=self.check({'items':[dict(id='a',left='<b>💡</b>'),dict(id='b')]});self.assertNotIn('<b>💡</b>',h);self.assertEqual(h.count('data-count="unknown"'),5)
  with self.assertRaises(ValueError):render({'items':[dict(id=str(i))for i in range(65)]})
