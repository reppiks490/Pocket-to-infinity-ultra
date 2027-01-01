import unittest
from fractions import Fraction as F
from sequence_product import product
class Test(unittest.TestCase):
 def test_simple(self):
  a=product({'left':['1','2'],'right':['3','4']});self.assertEqual([r['exact']for r in a['rows']],['3','10','8']);self.assertEqual(a['sum'],'21')
 def test_cancellation(self):
  a=product({'left':['1000000000000000000','1','-1000000000000000000'],'right':['1','1','1']});self.assertEqual(a['rows'][2]['exact'],'1');self.assertTrue(a['rows'][2]['float_error']);self.assertEqual(a['sum'],'3')
 def test_signed_fraction(self):
  a=product({'left':['1/2','-1/3'],'right':['-2','3']});self.assertEqual([r['exact']for r in a['rows']],['-1','13/6','-1'])
 def test_boundary(self):
  d={'left':['1']*32,'right':['1']*32};a=product(d);self.assertEqual([r['terms']for r in a['rows']],list(range(1,33))+list(range(31,0,-1)));self.assertEqual(a['sum'],'1024');self.assertEqual(len(a['rows']),63)
 def test_reject(self):
  for d in ({'left':[],'right':['1']},{'left':['1']*33,'right':['1']},{'left':[1],'right':['1']},{'left':['1/0'],'right':['1']},{'left':['NaN'],'right':['1']},{'left':['1'],'right':['1'],'extra':0}):
   with self.assertRaises(ValueError):product(d)
