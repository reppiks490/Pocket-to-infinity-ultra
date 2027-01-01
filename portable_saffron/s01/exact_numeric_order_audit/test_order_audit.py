import unittest
from order_audit import evaluate,load
class Tests(unittest.TestCase):
 def test_ties(self):
    r=evaluate({'values':['2','1','2/2','3']})
    self.assertEqual((r['greater'],r['equal'],r['less'],r['pairs'],r['inversion_fraction']),(2,1,3,6,'1/3'))
    self.assertEqual(r['stable_sorted_indices'],[1,2,0,3])
    self.assertEqual([x['earlier_greater'] for x in r['records']],[0,1,1,0])
 def test_near_values(self):
    r=evaluate({'values':['999999999999','999999999998.999999999999']})
    self.assertEqual((r['greater'],r['equal'],r['nondecreasing']),(1,0,False))
 def test_max(self):
    r=evaluate({'values':[str(i) for i in range(128,0,-1)]})
    self.assertEqual((r['greater'],r['pairs'],r['inversion_fraction']),(8128,8128,'1'))
    self.assertEqual(r['stable_sorted_indices'],list(range(127,-1,-1)))
 def test_single(self):
    r=evaluate({'values':['0']});self.assertEqual((r['pairs'],r['inversion_fraction'],r['nondecreasing']),(0,None,True))
 def test_refusal(self):
    for a in ([],['0']*129,[True],['1/0'],['1e3'],['9999999999999']):
      with self.assertRaises(ValueError):evaluate({'values':a})
    with self.assertRaises(ValueError):load('{"values":["1"],"values":["2"]}')
