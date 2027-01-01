import unittest
from exact_count import encode,decode
class Tests(unittest.TestCase):
 def test_boundary(self):
  for n in (0,1,2**53-1,2**53,2**53+1,10**32+1,10**288):
   r=encode(n);self.assertEqual(decode(r),n);self.assertEqual(r["exact"],str(n))
   self.assertEqual(r["safe_number"],n if n<=2**53-1 else None)
 def test_invalid(self):
  for n in (True,-1,1.0,10**320):
   with self.assertRaises(ValueError):encode(n)
  for r in ({"exact":"001","safe_number":1},{"exact":"1","safe_number":True},{"exact":"9007199254740993","safe_number":9007199254740992},{"exact":"1","safe_number":None},{"exact":"-0","safe_number":0}):
   with self.assertRaises(ValueError):decode(r)
if __name__=="__main__":unittest.main()
