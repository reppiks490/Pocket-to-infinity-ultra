import unittest
from sparse_pairs import sparse
def d(*rows):return dict(categories=[dict(id=f'C{i}',**x) for i,x in enumerate(rows)],places=2,mode='half_even')
class Test(unittest.TestCase):
 def test_states(self):
  r=sparse(d({},dict(count=None),dict(count=' '),dict(count=False),dict(count='0'),dict(count=0),dict(count=2)))
  self.assertEqual([v['state'] for v in r['records']],['absent','null','blank','invalid','invalid','observed','observed']);self.assertEqual(r['coverage'],'2/7');self.assertEqual(r['recorded_total'],2);self.assertIsNone(r['full_total']);self.assertIsNone(r['full_metrics']);self.assertEqual(r['observed_subset']['same_without_replacement'],'1')
 def test_zero_vs_none(self):
  a=sparse(d({}));b=sparse(d(dict(count=0),{}));c=sparse(d(dict(count=0)))
  self.assertIsNone(a['observed_subset']);self.assertIsNone(a['recorded_total']);self.assertEqual(b['recorded_total'],0);self.assertIsNone(b['full_metrics']);self.assertEqual(c['full_total'],0);self.assertIsNone(c['full_metrics']['same_with_replacement'])
 def test_complete(self):
  r=sparse(d(dict(count=1),dict(count=2)));self.assertEqual(r['observed_subset'],r['full_metrics']);self.assertEqual(r['full_metrics']['same_without_replacement'],'1/3')
 def test_max(self):
  r=sparse(d(*([dict(count=999999999999),{}]*64)));self.assertEqual(r['coverage'],'1/2');self.assertEqual(r['recorded_total'],64*999999999999);self.assertIsNone(r['full_metrics'])
 def test_refusals(self):
  for x in ({},d(),d(*([{}]*129)),dict(categories=[{'id':'A'},{'id':'A'}],places=2,mode='half_even'),dict(categories=[{'id':'A','extra':1}],places=2,mode='half_even')):
   with self.assertRaises(ValueError):sparse(x)
if __name__=='__main__':unittest.main()
