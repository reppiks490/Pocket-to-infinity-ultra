import unittest
from sparse_finite_period import sparse
class Tests(unittest.TestCase):
 def test_transitive(self):
    d={'positions':[{'value':'0'},{},{},{},{'value':'1'}],'periods':[2]}
    x=sparse(d)['candidates'][0]
    self.assertEqual((x['known_direct_pairs'],x['direct_mismatches'],x['conflicting_residues'],x['status']), (0,0,[0],'disproven'))
    self.assertEqual(x['witnesses'],[{'residue':0,'first':0,'conflict':4}])
    self.assertFalse(x['full_compatible'])
 def test_unknown(self):
    x=sparse({'positions':[{}, {}, {}],'periods':[1,2]})
    self.assertEqual(x['candidates'][0]['status'],'unobserved');self.assertIsNone(x['least_verified_tested'])
    self.assertIsNone(x['candidates'][0]['full_compatible'])
 def test_complete(self):
    x=sparse({'positions':[{'value':'1'},{'value':'2'},{'value':'2/2'},{'value':'2'}],'periods':[2,1]})
    self.assertEqual([c['status'] for c in x['candidates']],['verified','disproven'])
    self.assertEqual(x['least_verified_tested'],2);self.assertTrue(x['candidates'][0]['whole_repeats'])
 def test_states(self):
    x=sparse({'positions':[{}, {'value':None},{'value':' '},{'value':False},{'value':'0'}],'periods':[1]})
    self.assertEqual(x['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
    self.assertEqual(x['candidates'][0]['status'],'compatible_with_observations')
    self.assertIsNone(x['candidates'][0]['whole_repeats'])
 def test_refusal(self):
    for d in ({'positions':[{}],'periods':[1]},{'positions':[{},{}],'periods':[0]},{'positions':[{},{}],'periods':[1,1]},{'positions':[{},None],'periods':[1]}):
      with self.assertRaises(ValueError):sparse(d)
