import unittest
from html.parser import HTMLParser
from pathlib import Path
from budget_report import render,source
class P(HTMLParser):
 def __init__(self):super().__init__();self.captions=[];self.c=False;self.cells=0;self.tags=[]
 def handle_starttag(self,tag,attrs):
  self.tags.append(tag)
  if tag=='caption':self.c=True
  if tag=='td':self.cells+=1
 def handle_endtag(self,tag):
  if tag=='caption':self.c=False
 def handle_data(self,d):
  if self.c:self.captions.append(d)
class Test(unittest.TestCase):
 def test_exact(self):
  a=render();self.assertEqual(a,render());p=P();p.feed(a);self.assertEqual(p.captions,['Single-copy fixed fixture sizes in bytes','Workbook correction and part budgets']);self.assertEqual(p.cells,27);self.assertNotIn('script',p.tags);self.assertIn('407609',a);self.assertIn('[89, 57]',a);self.assertIn('[121, 25]',a)
 def test_tamper(self):
  p=Path('compact-result.json');b=p.read_bytes()
  try:
   p.write_bytes(b+b'\n')
   with self.assertRaises(ValueError):source()
  finally:p.write_bytes(b)
if __name__=='__main__':unittest.main()
