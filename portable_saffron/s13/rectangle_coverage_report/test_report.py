import csv,io,json,unittest
from html.parser import HTMLParser
from pathlib import Path
from rect_csv import export
from rect_report import render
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
  h=self.check(json.loads(Path('example.json').read_text()));self.assertIn('data-rectangle="a"',h);self.assertNotIn('data-rectangle="b"',h);self.assertIn('known_subset',h)
 def test_max(self):
  O=10**18;d={'rectangles':[dict(id=f'r{i}',x0=str(O+2*i),y0=str(O+2*i),x1=str(O+2*i+1),y1=str(O+2*i+1))for i in range(32)]};h=self.check(d);self.assertEqual(h.count('data-rectangle='),32);self.assertIn('data-omitted="0"',h)
 def test_literal(self):
  d={'rectangles':[dict(id='a',x0='<b>💡</b>'),dict(id='b',x0='0',y0='0',x1='1',y1='1')]};h=self.check(d);self.assertNotIn('<b>💡</b>',h)
  self.assertIn('No valid rectangles available',self.check({'rectangles':[{'id':'a'}]}))
  self.assertIn('data-omitted="1"',self.check({'rectangles':[dict(id='a',x0='0',y0='0',x1='1',y1='1'),dict(id='b',x0='0',y0='0',x1='1000000000',y1='1000000000')]}))
  with self.assertRaises(ValueError):render({'rectangles':[{'id':'a'}]*33})
