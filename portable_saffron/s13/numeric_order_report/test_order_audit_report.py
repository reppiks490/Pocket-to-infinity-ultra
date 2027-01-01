import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from order_audit_report import report
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.tables=[];self.cur=None;self.row=None;self.cell=None
 def handle_starttag(self,tag,attrs):
    if tag=='table':self.cur=[];self.tables.append(self.cur)
    if tag=='tr':self.row=[];self.cur.append(self.row)
    if tag in ('th','td'):self.cell=''
    if tag in ('script','iframe','object'):raise AssertionError(tag)
 def handle_data(self,s):
    if self.cell is not None:self.cell+=s
 def handle_endtag(self,tag):
    if tag in ('th','td'):self.row.append(self.cell);self.cell=None
class Tests(unittest.TestCase):
 def test_sample(self):
    p=Parser();p.feed(report(json.loads(Path('example.json').read_text())))
    self.assertEqual(len(p.tables),4)
    self.assertIn(['Greater (inversions)','5','Unavailable'],p.tables[0])
    self.assertIn(['Equal','1','Unavailable'],p.tables[0])
    self.assertIn(['0','7','Unavailable'],p.tables[2]);self.assertIn(['1','False','absent','null','Unavailable','Unavailable','Unavailable','Unavailable'],p.tables[3])
 def test_max(self):
    p=Parser();p.feed(report({'positions':[{'value':str(i%2)} for i in range(128)]}))
    self.assertEqual(len(p.tables[2]),129);self.assertEqual(len(p.tables[3]),129)
 def test_raw(self):
    h=report({'positions':[{'value':'<script>é&</script>'}]});self.assertNotIn('<script>',h);p=Parser();p.feed(h)
    self.assertIn('invalid',p.tables[3][1])
    with self.assertRaises(ValueError):report({})
