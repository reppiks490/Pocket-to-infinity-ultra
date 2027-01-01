import unittest
from rank_compare import compare
class Test(unittest.TestCase):
 def test_order(self):
  a=compare({'items':[{'id':'a','left':'1','right':'7'},{'id':'b','left':'2','right':'8'},{'id':'c','left':'3','right':'9'}]});self.assertEqual(a['counts']['concordant'],3);self.assertEqual(a['tau_a'],'1');self.assertEqual(a['tau_b_squared'],'1')
 def test_reverse(self):
  a=compare({'items':[dict(id=str(i),left=str(i),right=str(-i))for i in range(5)]});self.assertEqual(a['counts']['discordant'],10);self.assertEqual(a['gamma'],'-1');self.assertEqual(a['tau_b_sign'],-1)
 def test_ties(self):
  a=compare({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='0',right='1'),dict(id='c',left='1',right='1'),dict(id='d',left='1',right='1')]});self.assertEqual(a['counts'],dict(concordant=2,discordant=0,left_tie=1,right_tie=2,both_tie=1));self.assertEqual(a['tau_a'],'1/3');self.assertEqual(a['tau_b_squared'],'1/3')
 def test_offset(self):
  a=compare({'items':[dict(id=str(i),left=str(10**18+i),right=str(i))for i in range(64)]});self.assertEqual(a['counts']['concordant'],2016);self.assertEqual(a['float_pair_disagreements'],2016);self.assertEqual(a['items'][0]['counts']['concordant'],63)
 def test_undefined(self):
  a=compare({'items':[dict(id='a',left='0',right='0'),dict(id='b',left='0',right='0')]});self.assertIsNone(a['gamma']);self.assertIsNone(a['tau_b_squared']);self.assertEqual(a['tau_a'],'0')
 def test_refuse(self):
  for items in ([],[dict(id='a',left='0',right='0')],[dict(id='a',left='0',right='0')]*2,[dict(id='a',left='NaN',right='0'),dict(id='b',left='0',right='0')],[dict(id=str(i),left='0',right='0')for i in range(65)]):
   with self.assertRaises(ValueError):compare({'items':items})
