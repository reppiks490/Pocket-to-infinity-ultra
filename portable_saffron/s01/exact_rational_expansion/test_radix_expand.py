import unittest
from radix_expand import expand
class Test(unittest.TestCase):
 def test_terminating(self):
  a=expand({'value':'-5/8','base':2,'max_digits':3});self.assertEqual(a['text'],'-0.101');self.assertEqual(a['status'],'terminating');self.assertEqual(a['error'],'0')
 def test_repeat(self):
  a=expand({'value':'1/6','base':10,'max_digits':2});self.assertEqual(a['text'],'0.1(6)');self.assertEqual(a['nonrepeating'],'1');self.assertEqual(a['repeat'],'6');self.assertEqual(a['status'],'repeating')
 def test_prefix(self):
  a=expand({'value':'1/7','base':10,'max_digits':5});self.assertEqual(a['status'],'truncated');self.assertIsNone(a['repeat']);self.assertEqual(a['digits'],'14285');self.assertEqual(a['error'],'1/140000')
 def test_exact_limit(self):
  a=expand({'value':'1/7','base':10,'max_digits':6});self.assertEqual(a['repeat'],'142857');self.assertEqual(a['text'],'0.(142857)')
 def test_integer_zero(self):
  a=expand({'value':'-0','base':36,'max_digits':1});self.assertEqual(a['text'],'0');self.assertEqual(a['raw'],'-0');self.assertEqual(expand({'value':'255','base':16,'max_digits':1})['text'],'FF')
 def test_reject(self):
  for b,n,v in [(1,1,'1'),(37,1,'1'),(2,0,'1'),(2,129,'1'),(2,True,'1'),(3,1,'1/0')]:
   with self.assertRaises(ValueError):expand({'value':v,'base':b,'max_digits':n})
