import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from table_window_report import report
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.rows=0;self.text=[];self.tags=[]
    def handle_starttag(self,t,a):self.tags.append(t);self.rows+=int(t=='tr')
    def handle_data(self,d):self.text.append(d)
class Report(unittest.TestCase):
    def sample(self):return json.loads(Path('example.json').read_text())
    def test_sample(self):
        p=Parser();p.feed(report(self.sample()))
        self.assertEqual(p.rows,27);self.assertIn('Unavailable',p.text);self.assertIn('0',p.text);self.assertNotIn('script',p.tags)
    def test_max(self):
        p=Parser();p.feed(report(dict(table=[[{}]*16 for _ in range(16)],windows=[[0,0,16,16]]*32,places=2,mode='half_even')))
        self.assertEqual(p.rows,389)
    def test_escape_refusal(self):
        d=self.sample();d['table'][0][0]={'value':'<script>😀</script>'};s=report(d);self.assertNotIn('<script>',s);self.assertIn('&lt;script&gt;',s)
        d['windows'][0]=[0,0,3,3]
        with self.assertRaises(ValueError):report(d)
