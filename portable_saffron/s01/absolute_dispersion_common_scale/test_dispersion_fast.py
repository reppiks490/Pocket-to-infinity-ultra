import unittest,random,itertools
from dispersion import evaluate as old
from dispersion_fast import evaluate as new
class Test(unittest.TestCase):
 def compare(self,vals):self.assertEqual(old(dict(values=vals)),new(dict(values=vals)))
 def test_exhaustive(self):
  for a in itertools.product(['-2','-1/3','0','1/3','2'],repeat=4):self.compare(list(a))
 def test_seeded(self):
  rng=random.Random(92)
  for n in range(1,33):self.compare([f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(1,999999999999)}' for _ in range(n)])
 def test_mixed_max(self):
  rng=random.Random(920)
  self.compare([f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(999000000000,999999999999)}' for _ in range(128)])
 def test_refusal(self):
  for d in ({},dict(values=[]),dict(values=[True]),dict(values=['1/0']),dict(values=['1e3']),dict(values=['0']*129),dict(values=['1234567890123'])):
   with self.assertRaises(ValueError):new(d)
if __name__=='__main__':unittest.main()
