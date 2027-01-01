import unittest
from decimal_representation import evaluate,describe,parse,load
class Test(unittest.TestCase):
 def test_terminating(self):
  for raw,scale,value in [('1/8',3,'0.125'),('-15/6',1,'-2.5'),('0.000',0,'0'),('10/2',0,'5'),('1/40',3,'0.025'),('1/549755813888',39,'0.000000000001818989403545856475830078125')]:
   d=describe(parse(raw));self.assertEqual((d['minimum_places'],d['decimal']), (scale,value))
 def test_repeating(self):
  for raw,rest in [('1/3',3),('7/30',3),('1/21',21),('1/999999999999',999999999999)]:
   d=describe(parse(raw));self.assertFalse(d['terminates']);self.assertIsNone(d['decimal']);self.assertEqual(d['residual_denominator'],str(rest))
 def test_exact_scale(self):
  d=evaluate({'values':['1/8','2/6','-0','5'],'places':2})
  self.assertEqual([x['fits_places'] for x in d['records']],[False,False,True,True]);self.assertEqual(d['fits_count'],2)
  self.assertEqual(evaluate({'values':['1/2']*128,'places':40})['fits_count'],128)
 def test_rational_roundtrip(self):
  for a in range(-10,11):
   for b in (1,2,4,5,8,10,16,20,25,40):
    r=parse(f'{a}/{b}');d=describe(r);self.assertEqual(parse(d['decimal']),r) if d['minimum_places']<=12 else self.fail()
 def test_refusal(self):
  for bad in ['1/0','1e3',' 1','1/0002','NaN',True,'1234567890123']:
   with self.assertRaises(ValueError):parse(bad)
  for d in [{'values':[],'places':2},{'values':['1'],'places':True},{'values':['1'],'places':41},{'values':['0']*129,'places':0}]:
   with self.assertRaises(ValueError):evaluate(d)
  with self.assertRaises(ValueError):load('{"x":1,"x":2}')
if __name__=='__main__':unittest.main()
