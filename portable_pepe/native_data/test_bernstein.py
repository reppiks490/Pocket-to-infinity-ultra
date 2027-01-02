import unittest
from fractions import Fraction as F
from bernstein import evaluate,convert,load
class Test(unittest.TestCase):
 def test_quadratic(self):
  r=evaluate({'power':['0','1','-1'],'degree':2,'queries':['0','1/2','1']});self.assertEqual(r['bernstein'],['0','1/2','0']);self.assertEqual(r['global_bounds'],['0','1/2']);self.assertEqual(r['subdivision_bounds'],['0','1/4']);self.assertEqual([x['value'] for x in r['queries']],['0','1/4','0'])
 def test_constant(self):
  r=evaluate({'power':['-3'],'degree':12,'queries':['1/3']});self.assertEqual(r['bernstein'],['-3']*13);self.assertEqual(r['subdivision_bounds'],['-3','-3'])
 def test_elevation(self):
  r=evaluate({'power':['0','1'],'degree':3,'queries':['1/3']});self.assertEqual(r['bernstein'],['0','1/3','2/3','1']);self.assertEqual(r['queries'][0]['value'],'1/3')
 def test_max(self):
  r=evaluate({'power':['1/999999999999']*13,'degree':12,'queries':[f'{i}/63' for i in range(64)]});self.assertEqual(len(r['queries']),64);self.assertEqual(len(r['bernstein']),13)
 def test_signed(self):
  r=evaluate({'power':['-1','0','-1'],'degree':2,'queries':['0','1']});self.assertEqual(r['global_bounds'],['-2','-1']);self.assertEqual(r['queries'][1]['value'],'-2')
 def test_refusals(self):
  for d in [{'power':[],'degree':1,'queries':['0']},{'power':['0','1'],'degree':0,'queries':['0']},{'power':['1'],'degree':13,'queries':['0']},{'power':['1'],'degree':True,'queries':['0']},{'power':['1'],'degree':1,'queries':['-1']},{'power':['1'],'degree':1,'queries':['2']},{'power':['1/0'],'degree':1,'queries':['0']}]:
   with self.assertRaises(ValueError):evaluate(d)
  with self.assertRaises(ValueError):load('{"degree":1,"degree":2}')
