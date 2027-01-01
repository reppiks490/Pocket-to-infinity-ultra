import unittest
from cdf_distance import evaluate
def run(rows):return evaluate(dict(items=[dict(point=x,a=a,b=b) for x,a,b in rows]))
class Test(unittest.TestCase):
 def test_example(self):
  r=run([('0','1','0'),('2','1','1'),('5','0','1')]);self.assertEqual((r['cdf_area'],r['max_cdf_difference']),('5/2','1/2'))
 def test_equal(self):self.assertEqual(run([('2','1','3'),('0','2','6')])['cdf_area'],'0')
 def test_zero(self):self.assertIsNone(run([('0','0','1')])['cdf_area'])
 def test_max(self):
  r=run([(str(10**22+i),'1' if i==0 else '0','1' if i==63 else '0') for i in range(64)]);self.assertEqual((r['cdf_area'],r['max_cdf_difference']),('63','1'))
 def test_refusal(self):
  for rows in ([],[('0','-1','0')],[('1','1','1'),('1.0','0','0')],[('x','1','1')],[('0','1/0','1')]):
   with self.assertRaises(ValueError):run(rows)
if __name__=='__main__':unittest.main()
