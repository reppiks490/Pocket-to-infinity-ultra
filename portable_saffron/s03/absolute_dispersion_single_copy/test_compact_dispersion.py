import unittest,json,copy
from compact_dispersion import pack,expand,dump
from sparse_dispersion import sparse
from benchmark import fixtures
class Test(unittest.TestCase):
 def check(self,d):
  r=sparse(d);p=pack(d);self.assertEqual(dump(expand(json.loads(dump(p)))),dump(r));self.assertNotIn('full_metrics',p['payload']);return r,p
 def test_full_max(self):
  vals=[dict(value=x) for x in fixtures()['128']['values']];r,p=self.check(dict(values=vals,places=40,mode='half_even'))
  self.assertEqual(p['full_state'],'same_as_observed');self.assertGreater(len(dump(r)),524288);self.assertLess(len(dump(p)),524288)
 def test_sparse_zero(self):
  r,p=self.check(dict(values=[{},dict(value='0'),dict(value=None),dict(value=False)],places=2,mode='half_even'));self.assertEqual(p['full_state'],'unavailable');self.assertIsNone(r['full_metrics']);self.assertEqual(r['observed_subset']['median_absolute_deviation'],'0')
 def test_no_observed(self):
  r,p=self.check(dict(values=[{}],places=2,mode='half_even'));self.assertIsNone(p['payload']['observed_subset']);self.assertIsNone(r['full_metrics'])
 def test_tamper(self):
  p=pack(dict(values=[dict(value='1'),dict(value='2')],places=2,mode='half_even'))
  for edit in (lambda x:x.update(full_state='unavailable'),lambda x:x['payload'].update(observed=1),lambda x:x['payload']['records'][0].update(raw='3'),lambda x:x['payload']['observed_subset'].update(mean='7'),lambda x:x['payload'].update(full_metrics=None)):
   q=copy.deepcopy(p);edit(q)
   with self.assertRaises(ValueError):expand(q)
if __name__=='__main__':unittest.main()
