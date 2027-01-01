import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from radix_csv import export
from radix_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('Known 3 of 5 input values',h);self.assertIn('data-code="P"',h);self.assertIn('data-code="A"',h)
 def test_max(self):
  d=dict(rows=[dict(id=str(i),value='1/131')for i in range(64)],base=10,max_digits=128,places=2,mode='half_even');h=self.check(d);self.assertEqual(h.count('data-index='),64);self.assertIn('Known 64 of 64 input values',h)
 def test_literal(self):
  d=dict(rows=[dict(id='a',value='<b>💡</b>'),dict(id='b')],base=10,max_digits=5,places=2,mode='half_even');h=self.check(d);self.assertNotIn('<b>💡</b>',h);self.assertIn('data-code="I"',h);self.assertIn('Known 0 of 2 input values',h)
  with self.assertRaises(ValueError):render({**d,'rows':[dict(id=str(i))for i in range(65)]})
