import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from count_csv import export
from count_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('Known subset only',h);self.assertIn('first 1 of 1 bins',h)
 def test_max(self):
  d={'left':[{'value':str(i*32),'count':'1000000000000'} for i in range(32)],'right':[{'value':str(i),'count':'1000000000000'} for i in range(32)]};h=self.check(d);self.assertIn('first 64 of 1024 bins',h);self.assertEqual(h.count('data-ordinal='),64)
 def test_literal(self):
  d={'left':[{'value':'<b>💡</b>','count':None}],'right':[{'value':'0','count':'0'}]};h=self.check(d);self.assertNotIn('<b>💡</b>',h);self.assertIn('No valid count composition',h)
  with self.assertRaises(ValueError):render({'left':[{}]*33,'right':[{}]})
