import unittest
from fractions import Fraction as F
from projection import evaluate
class Tests(unittest.TestCase):
 def test_standard(self):
  r=evaluate({'vector':['3','4'],'axis':['1','1']});self.assertEqual(r['coefficient'],'7/2');self.assertEqual(r['projection'],['7/2','7/2']);self.assertEqual(r['residual'],['-1/2','1/2']);self.assertEqual(r['orthogonality_dot'],'0');self.assertEqual(r['cosine_squared'],'49/50')
 def test_zero(self):
  r=evaluate({'vector':['1'],'axis':['0']});self.assertEqual(r['status'],'undefined_zero_axis');self.assertIsNone(r['projection'])
  r=evaluate({'vector':['0','0'],'axis':['1','1']});self.assertEqual(r['projection'],['0','0']);self.assertIsNone(r['cosine_squared'])
 def test_cancellation(self):
  r=evaluate({'vector':['100000000000000000000001','100000000000000000000000'],'axis':['1','-1']});self.assertEqual(r['dot'],'1');self.assertEqual(r['coefficient'],'1/2')
 def test_max(self):
  r=evaluate({'vector':[str(i)+'/17' for i in range(32)],'axis':[str(i+1)+'/19' for i in range(32)]});self.assertEqual(r['dimensions'],32);self.assertEqual(F(r['projection_norm_squared'])+F(r['residual_norm_squared']),F(r['vector_norm_squared']));self.assertEqual(r['orthogonality_dot'],'0')
 def test_refusal(self):
  for o in ({'vector':[],'axis':[]},{'vector':['1'],'axis':['0','1']},{'vector':[True],'axis':['1']},{'vector':['1/0'],'axis':['1']},{'vector':['0']*33,'axis':['1']*33},{'vector':['1'*25],'axis':['1']}):
   with self.assertRaises(ValueError):evaluate(o)
if __name__=='__main__':unittest.main()
