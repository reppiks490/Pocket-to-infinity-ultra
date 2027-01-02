import unittest
from sparse_dispersion import sparse
def d(*rows):return dict(values=list(rows),places=2,mode='half_even')
class Test(unittest.TestCase):
 def test_states(self):
  r=sparse(d({'value':'0'},{},{'value':None},{'value':' '},{'value':False},{'value':'2'}));self.assertEqual([x['state'] for x in r['records']],['observed','absent','null','blank','invalid','observed']);self.assertEqual(r['coverage'],'1/3');self.assertIsNone(r['full_metrics']);self.assertEqual(r['observed_subset']['median_absolute_deviation'],'1');self.assertEqual([x['original_index'] for x in r['observed_subset']['rows']],[0,5])
 def test_none_zero(self):
  self.assertIsNone(sparse(d({}))['observed_subset']);r=sparse(d({'value':'0'},{}));self.assertEqual(r['observed_subset']['median_absolute_deviation'],'0');self.assertIsNone(r['full_metrics'])
 def test_complete(self):
  r=sparse(d({'value':'0'},{'value':'2'}));self.assertEqual(r['full_metrics'],r['observed_subset']);self.assertEqual(r['full_metrics']['median_absolute_deviation'],'1')
 def test_max(self):
  r=sparse(d(*([{'value':'999999999999'},{}]*64)));self.assertEqual(r['observed'],64);self.assertEqual(r['coverage'],'1/2');self.assertEqual(r['observed_subset']['median_absolute_deviation'],'0')
 def test_refusals(self):
  for x in ({},d(),d(*([{}]*129)),d({'value':'1','extra':0}),d('1')):
   with self.assertRaises(ValueError):sparse(x)
if __name__=='__main__':unittest.main()
