import unittest
from fractions import Fraction as F
from category_pairs import evaluate,load
def d(*counts):return dict(categories=[dict(id=f'C{i}',count=k) for i,k in enumerate(counts)])
class Test(unittest.TestCase):
 def test_known(self):
  r=evaluate(d(2,1));self.assertEqual(r['same_with_replacement'],'5/9');self.assertEqual(r['same_without_replacement'],'1/3');self.assertEqual(r['different_without_replacement'],'2/3');self.assertEqual(r['effective_categories'],'9/5')
 def test_empty_single(self):
  for counts in ((0,0),(1,0)):
   r=evaluate(d(*counts));self.assertIsNone(r['same_without_replacement'])
  self.assertIsNone(evaluate(d(0))['same_with_replacement']);self.assertEqual(evaluate(d(1))['same_with_replacement'],'1')
 def test_equal(self):
  r=evaluate(d(3,3,3));self.assertEqual(r['effective_categories'],'3');self.assertEqual(r['same_without_replacement'],'1/4')
 def test_max(self):
  r=evaluate(d(*([999999999999]*128)));self.assertEqual(r['effective_categories'],'128');self.assertEqual(r['same_with_replacement'],'1/128');self.assertEqual(sum(F(x['same_without']) for x in r['rows']),F(r['same_without_replacement']))
 def test_scaling(self):
  a,b=evaluate(d(1,2,3)),evaluate(d(10,20,30));self.assertEqual(a['same_with_replacement'],b['same_with_replacement']);self.assertNotEqual(a['same_without_replacement'],b['same_without_replacement'])
 def test_refusals(self):
  for v in ({},d(),d(-1),d(True),d(10**12),d(*([1]*129)),dict(categories=[dict(id='A',count=1),dict(id='A',count=2)])):
   with self.assertRaises(ValueError):evaluate(v)
  with self.assertRaises(ValueError):load('{"categories":[],"categories":[]}')
if __name__=='__main__':unittest.main()
