import json,unittest
from pathlib import Path
from render_allocation import render
def sample():return json.loads(Path('example.json').read_text())
class Tests(unittest.TestCase):
 def test_example(self):
  a=sample();h=render(a);self.assertIn('Conditional shortfall range',h);self.assertIn('3–5',h);self.assertIn('data-state="absent"',h);self.assertNotIn('<script',h);self.assertEqual(h,render(a))
 def test_zero_and_escape(self):
  a=sample();a['observations'][0]['delivered']='<b>&"';h=render(a);self.assertIn('&lt;b&gt;&amp;',h);self.assertNotIn('<b>&"',h)
  h=render(dict(plan=dict(total=0,rows=[]),observations=[]));self.assertIn('No declared rows',h)
 def test_refuse(self):
  a=sample();a['plan']['total']=0
  with self.assertRaises(ValueError):render(a)
if __name__=='__main__':unittest.main()
