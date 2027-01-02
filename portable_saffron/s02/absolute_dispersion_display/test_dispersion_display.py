import unittest
from dispersion_display import evaluate,rounded
def d(v,p=2,m='half_even'):return dict(values=v,places=p,mode=m)
class Test(unittest.TestCase):
 def test_signed(self):
  self.assertEqual(rounded('-5/2',0,'half_even'),'-2');self.assertEqual(rounded('-5/2',0,'half_up'),'-3');self.assertEqual(rounded('-1/1000',2,'half_even'),'0.00')
 def test_loss(self):
  r=evaluate(d(['999999999999.000000000001','999999999999.000000000002','999999999999.000000000003']))
  self.assertEqual(r['median_absolute_deviation'],'1/1000000000000');self.assertEqual(r['counterfactual_round_first']['median_absolute_deviation'],'0');self.assertEqual(r['counterfactual_delta']['median_absolute_deviation'],'-1/1000000000000')
 def test_exact_identity(self):
  r=evaluate(d(['0','1','2'],4));self.assertTrue(all(v=='0' for v in r['counterfactual_delta'].values()))
 def test_max(self):
  r=evaluate(d(['999999999999.999999999999','-999999999999.999999999999']*64,40));self.assertEqual(r['counterfactual_delta']['range'],'0')
 def test_refusal(self):
  for x in ({},d(['1'],41),d(['1'],True),d(['1'],2,'other')):
   with self.assertRaises(ValueError):evaluate(x)
if __name__=='__main__':unittest.main()
