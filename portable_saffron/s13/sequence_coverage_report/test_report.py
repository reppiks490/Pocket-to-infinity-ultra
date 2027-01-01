import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from sequence_csv import export
from sequence_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('data-kind="partial"',h);self.assertIn('data-kind="unavailable"',h);self.assertIn('data-kind="complete"',h)
 def test_max(self):
  d=dict(left_count=32,right_count=32,left={str(i):'1'for i in range(32)},right={str(i):'-1'for i in range(32)});h=self.check(d);self.assertEqual(h.count('data-index='),63);self.assertIn('data-omitted="0"',h)
 def test_literal(self):
  d=dict(left_count=3,right_count=1,left={'0':'<b>💡</b>','1':'1','2':'1000000000000000000'},right={'0':'1'});h=self.check(d);self.assertNotIn('<b>💡</b>',h);self.assertIn('data-omitted="1"',h)
  h=self.check(dict(left_count=2,right_count=2,left={'0':'0'},right={'0':'1','1':'1'}));self.assertIn('>0*</text>',h)
  with self.assertRaises(ValueError):render(dict(left_count=33,right_count=1,left={},right={}))
