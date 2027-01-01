import unittest
from finite_period import evaluate,load
class Tests(unittest.TestCase):
 def test_partial(self):
    r=evaluate({'values':['1','2','2/2','2','1'],'periods':[1,2,3,4]})
    p={x['period']:x for x in r['candidates']}
    self.assertEqual((p[2]['matches'],p[2]['mismatches'],p[2]['compatible'],p[2]['whole_repeats']), (3,0,True,False))
    self.assertEqual((p[1]['mismatches'],p[4]['compatible'],r['least_compatible_tested']), (4,True,2))
 def test_whole(self):
    r=evaluate({'values':['0','1','0','1'],'periods':[2,1]})
    self.assertTrue(r['candidates'][0]['whole_repeats']);self.assertEqual(r['least_compatible_whole_tested'],2)
 def test_float(self):
    r=evaluate({'values':['999999999999','999999999998.999999999999'],'periods':[1]})
    self.assertEqual(r['candidates'][0]['mismatches'],1);self.assertIsNone(r['least_compatible_tested'])
 def test_max(self):
    r=evaluate({'values':['0']*128,'periods':list(range(1,65))})
    self.assertEqual(len(r['candidates']),64);self.assertTrue(all(x['compatible'] for x in r['candidates']))
    self.assertEqual(r['candidates'][-1]['comparisons'],64)
 def test_refusal(self):
    for d in ({'values':['1'],'periods':[1]},{'values':['1','2'],'periods':[]},{'values':['1','2'],'periods':[1,1]},{'values':['1','2'],'periods':[True]},{'values':['1','2'],'periods':[2]},{'values':['0']*129,'periods':[1]},{'values':['1/0','1'],'periods':[1]}):
      with self.assertRaises(ValueError):evaluate(d)
    with self.assertRaises(ValueError):load('{"values":[],"values":[]}')
