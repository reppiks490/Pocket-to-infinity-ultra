import unittest,json
from pathlib import Path
from html.parser import HTMLParser
from recurrence_report import report
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.rows=0;self.text=[];self.tags=[]
    def handle_starttag(self,t,a):self.tags.append(t);self.rows+=int(t=='tr')
    def handle_data(self,d):self.text.append(d)
class Report(unittest.TestCase):
    def sample(self):return json.loads(Path('example.json').read_text())
    def test_sample(self):
        s=report(self.sample());p=Parser();p.feed(s)
        self.assertEqual(p.rows,2+3+8+12+6+5)
        self.assertIn('Unavailable',p.text);self.assertIn('0.00',p.text)
        self.assertNotIn('script',p.tags);self.assertIn('Term determinacy',p.text)
    def test_max(self):
        d=dict(coefficients=['1']+['0']*7,seeds=[{}]*8,bias='0',terms=32,places=2,mode='half_even');p=Parser();p.feed(report(d))
        self.assertEqual(p.rows,8+9+32+192+24+5)
    def test_escape_refusal(self):
        d=self.sample();d['seeds'][0]={'value':'<script>😀</script>'};s=report(d);self.assertNotIn('<script>',s);self.assertIn('&lt;script&gt;',s)
        d['terms']=33
        with self.assertRaises(ValueError):report(d)
