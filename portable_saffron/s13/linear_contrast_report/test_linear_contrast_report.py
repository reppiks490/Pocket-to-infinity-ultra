import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from linear_contrast_report import report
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
    a=json.loads(Path('example.json').read_text());h=report(a);p=Parser();p.feed(h)
    self.assertEqual(len(p.tables),5)
    self.assertIn(['Unknown','0','Unavailable','Unavailable','Unavailable','Unavailable'],p.tables[1])
    self.assertIn(['Zero','0','0','0','0','Unavailable'],p.tables[1])
    self.assertIn(['Unknown','A','1','undetermined','Unavailable','Unavailable'],p.tables[3])
    self.assertIn(['Known','A','0','zero_weight','0','0.00'],p.tables[3])
 def test_max(self):
    ids=['R'+str(i) for i in range(32)];a=dict(rows=[dict(id=i) for i in ids],contrasts=[dict(id='C'+str(i),weights=dict.fromkeys(ids,'0')) for i in range(16)],places=2,mode='half_even')
    p=Parser();p.feed(report(a));self.assertEqual(len(p.tables[3]),513);self.assertEqual(len(p.tables[4]),33)
 def test_raw(self):
    a=json.loads(Path('example.json').read_text());a['rows'][0]['value']='<script>é&</script>';h=report(a);self.assertNotIn('<script>',h);p=Parser();p.feed(h)
    self.assertIn('invalid',p.tables[4][1])
    with self.assertRaises(ValueError):report({})
