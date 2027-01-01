import unittest
from fractions import Fraction as F
from radix_parse import parse
from radix_expand import expand
from radix_round import round_value
class Test(unittest.TestCase):
 def test_finite(self):
  self.assertEqual(parse({'text':'-A.F','base':16})['exact'],'-175/16');self.assertEqual(parse({'text':'-0','base':10})['raw'],'-0')
 def test_repeating(self):
  self.assertEqual(parse({'text':'0.1(6)','base':10})['exact'],'1/6');self.assertEqual(parse({'text':'0.(01)','base':2})['exact'],'1/3');self.assertEqual(parse({'text':'0.(9)','base':10})['exact'],'1')
 def test_roundtrip(self):
  for b in range(2,37):
   for v in ('-5/8','1/6','12345','1/7'):
    a=expand(dict(value=v,base=b,max_digits=128))
    if a['status']!='truncated':self.assertEqual(F(parse(dict(text=a['text'],base=b))['exact']),F(v))
    r=round_value(dict(value=v,base=b,places=12,mode='half_even'));self.assertEqual(parse(dict(text=r['text'],base=b))['exact'],r['rounded'])
 def test_refuse(self):
  for text,b in [('0.142…',10),('0.2',2),('１',10),('a',16),('1.',10),('0.()',10),(' 1',10),('1e3',10),('1_0',10),('1'*257,2),('1',True)]:
   with self.assertRaises(ValueError):parse({'text':text,'base':b})
