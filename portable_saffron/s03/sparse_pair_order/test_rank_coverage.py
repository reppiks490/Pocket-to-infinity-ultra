import unittest
from rank_sparse import audit
class Test(unittest.TestCase):
 def test_complete(self):
  a=audit({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='1',right='1')]});self.assertEqual(a['full']['tau_a'],'1');self.assertEqual(a['known_pairs'],1)
 def test_sparse(self):
  a=audit({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='1',right='1'),dict(id='c',left='2'),dict(id='d',left=None,right='2')]});self.assertEqual(a['declared_pairs'],6);self.assertEqual(a['known_pairs'],1);self.assertEqual(a['pair_coverage'],'1/6');self.assertEqual(a['known']['tau_a'],'1');self.assertIsNone(a['full'])
 def test_states(self):
  a=audit({'items':[dict(id='a',left=False,right=''),dict(id='b',left='-0',right=None),dict(id='c',right='1')]});self.assertEqual([r['left']['state']for r in a['items']],['invalid','observed','absent']);self.assertEqual([r['right']['state']for r in a['items']],['blank','null','observed']);self.assertEqual(a['items'][1]['left']['exact'],'0');self.assertIsNone(a['known'])
 def test_max(self):
  a=audit({'items':[dict(id=str(i),left=str(i),right=str(-i))for i in range(64)]});self.assertEqual(a['known_pairs'],2016);self.assertEqual(a['paired_items'],64);self.assertEqual(a['known']['gamma'],'-1')
 def test_refusal(self):
  for items in ([{'id':'a'},{'id':'a'}],[{'id':'a','extra':1},{'id':'b'}],[{'id':'a'}],[{'id':str(i)}for i in range(65)]):
   with self.assertRaises(ValueError):audit({'items':items})
