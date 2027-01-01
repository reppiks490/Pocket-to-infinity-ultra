import unittest
from sparse_order_audit import sparse
class Tests(unittest.TestCase):
 def test_gap(self):
    r=sparse({'positions':[{'value':'2'},{},{'value':'1'},{'value':'2/2'}]})
    self.assertEqual((r['declared_pairs'],r['observed_pairs'],r['pair_coverage'],r['observed_greater'],r['observed_equal'],r['observed_less']), (6,3,'1/2',2,1,0))
    self.assertEqual(r['observed_inversion_fraction'],'2/3');self.assertIsNone(r['full_greater']);self.assertFalse(r['observed_nondecreasing'])
    self.assertEqual(r['observed_sorted_indices'],[2,3,0])
 def test_states(self):
    r=sparse({'positions':[{}, {'value':None},{'value':' '},{'value':False},{'value':'-0'}]})
    self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
    self.assertEqual(r['observed_pairs'],0);self.assertIsNone(r['observed_inversion_fraction']);self.assertEqual(r['records'][-1]['value'],'0')
 def test_complete(self):
    r=sparse({'positions':[{'value':'1'},{'value':'0'},{'value':'0'}]})
    self.assertEqual((r['full_greater'],r['full_equal'],r['full_less'],r['full_inversion_fraction']), (2,1,0,'2/3'))
 def test_empty(self):
    r=sparse({'positions':[{}]*128})
    self.assertEqual(r['observed_pairs'],0);self.assertEqual(r['observed_greater'],0);self.assertIsNone(r['observed_nondecreasing']);self.assertIsNone(r['full_greater'])
 def test_refusal(self):
    for a in ([],[{}]*129,[None],[{'other':1}]):
      with self.assertRaises(ValueError):sparse({'positions':a})
