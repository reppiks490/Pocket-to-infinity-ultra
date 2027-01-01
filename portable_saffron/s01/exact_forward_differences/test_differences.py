import unittest
from differences import evaluate
class Tests(unittest.TestCase):
 def test_quadratic(self):
  r=evaluate({'values':[str(i*i) for i in range(5)],'order':3})
  self.assertEqual(r['levels'][1]['values'],['1','3','5','7']);self.assertEqual(r['levels'][2]['values'],['2','2','2']);self.assertEqual(r['levels'][3]['values'],['0','0']);self.assertTrue(r['levels'][2]['constant'])
 def test_cancel(self):
  r=evaluate({'values':[str(10**30+i) for i in range(4)],'order':3});self.assertEqual(r['levels'][1]['values'],['1']*3);self.assertEqual(r['levels'][2]['values'],['0']*2)
 def test_fraction(self):
  r=evaluate({'values':['1/3','-1/2','1/7'],'order':2});self.assertEqual(r['levels'][1]['values'],['-5/6','9/14']);self.assertEqual(r['levels'][2]['values'],['31/21'])
 def test_max(self):
  r=evaluate({'values':[str(i**8) for i in range(64)],'order':8});self.assertEqual(r['total_cells'],540);self.assertEqual(r['levels'][8]['values'],['40320']*56)
 def test_refusal(self):
  good={'values':['0','1'],'order':1}
  for o in ({**good,'order':0},{**good,'order':2},{**good,'order':True},{**good,'values':['0','1/0']},{**good,'values':['0',1]},{**good,'values':['0']*65}):
   with self.assertRaises(ValueError):evaluate(o)
if __name__=='__main__':unittest.main()
