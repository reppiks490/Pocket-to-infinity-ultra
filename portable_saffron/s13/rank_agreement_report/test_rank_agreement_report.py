import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from rank_agreement_report import report
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.rows=0;self.text=[];self.tags=[]
    def handle_starttag(self,t,a):self.tags.append(t);self.rows+=int(t=='tr')
    def handle_data(self,d):self.text.append(d)
class Report(unittest.TestCase):
    def sample(self):return json.loads(Path('example.json').read_text())
    def test_sample(self):
        p=Parser();p.feed(report(self.sample()));self.assertEqual(p.rows,14);self.assertIn('0.866',p.text);self.assertIn('3/4',p.text);self.assertIn('Unavailable',p.text)
    def test_max(self):
        p=Parser();p.feed(report(dict(pairs=[{'x':str(i),'y':str(i)} for i in range(64)],places=2,mode='half_even')))
        self.assertEqual(p.rows,133)
    def test_escape_refusal(self):
        d=self.sample();d['pairs'][0]['x']='<script>😀</script>';s=report(d);self.assertNotIn('<script>',s);self.assertIn('&lt;script&gt;',s)
        d['pairs']=[]
        with self.assertRaises(ValueError):report(d)
