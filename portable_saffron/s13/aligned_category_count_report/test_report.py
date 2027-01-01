import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from histogram_csv import export
from histogram_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('unknown_incomplete: first 3 of 3 categories',h);self.assertIn('data-code="?"',h)
 def test_max(self):
  k=[f'c{i}'for i in range(128)];d={'categories':k,'left':{x:'1'for x in k},'right':{x:'2'for x in k}};h=self.check(d);self.assertEqual(h.count('data-category='),64);self.assertIn('first 64 of 128 categories',h)
 def test_literal(self):
  d={'categories':['a','b'],'left':{'a':'<b>💡</b>','b':'0'},'right':{'b':'0'}};h=self.check(d);self.assertNotIn('<b>💡</b>',h);self.assertIn('insufficient_paired_counts',h)
  with self.assertRaises(ValueError):render({**d,'categories':['a']*129})
