import unittest
from curve import analyze
def req(points,queries):
 return dict(points=[dict(x=x,y=y) for x,y in points],queries=queries)
class Tests(unittest.TestCase):
 def test_piecewise(self):
  a=req([('0','0'),('2','4'),('5','1')],['0','1','2','3','5']);r=analyze(a)
  self.assertEqual([x['value_exact'] for x in r['queries']],['0','2','4','3','1']);self.assertEqual(r['area_exact'],'23/2')
 def test_precision(self):
  a=req([('10000000000000000','0'),('10000000000000001','1')],['10000000000000000.5']);r=analyze(a)
  self.assertEqual(r['queries'][0]['value_exact'],'1/2');self.assertEqual(r['queries'][0]['float_state'],'collapsed_x');self.assertEqual(r['area_exact'],'1/2')
 def test_cancellation(self):
  r=analyze(req([('0','10000000000000000'),('1','-10000000000000000'),('2','1')],['0.5','1.5']))
  self.assertEqual(r['queries'][0]['value_exact'],'0');self.assertEqual(r['queries'][1]['value_exact'],'-9999999999999999/2')
 def test_refusals(self):
  for a in [req([('0','0'),('0','1')],['0']),req([('1','0'),('0','1')],['0']),req([('0','0'),('1','1')],['2']),req([('0','0'),('1e0','1')],['0']),req([('0','0')],['0'])]:
   with self.assertRaises(ValueError):analyze(a)
if __name__=='__main__':unittest.main()
