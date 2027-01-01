import unittest,json,re
from pathlib import Path
from curve_report import render,plot
from curve_gap import audit
class Test(unittest.TestCase):
 def test_sample(self):
  a=json.loads(Path('example.json').read_text());h=render(a);self.assertIn('3/5',h);self.assertIn('Partial area',h);self.assertEqual(len(re.findall('data-covered=',h)),2);self.assertEqual(len(re.findall('data-gap=',h)),2);self.assertNotIn('<script',h);self.assertEqual(h,render(a))
 def test_missing_and_constant(self):
  a=dict(points=[dict(x='0',y='0'),dict(x='1',y='0')],queries=[]);r=plot(audit(a));self.assertRegex(r,'cy="142.500"')
  a['points'][0]['y']='<tag>&';a['points'][1]['y']=None;h=render(a);self.assertIn('&lt;tag&gt;&amp;',h);self.assertIn('No observed values',h);self.assertNotIn('<tag>',h)
 def test_refuse(self):
  with self.assertRaises(ValueError):render(dict(points=[dict(x='1'),dict(x='0')],queries=[]))
if __name__=='__main__':unittest.main()
