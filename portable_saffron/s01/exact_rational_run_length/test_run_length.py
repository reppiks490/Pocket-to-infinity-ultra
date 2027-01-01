import unittest
from run_length import evaluate,decode,load
class Tests(unittest.TestCase):
 def test_equivalence(self):
    r=evaluate({'values':['1','2/2','1.0','0','-0','1']})
    self.assertEqual(r['runs'],[{'start':0,'end':3,'length':3,'value':'1'},{'start':3,'end':5,'length':2,'value':'0'},{'start':5,'end':6,'length':1,'value':'1'}])
    self.assertEqual((r['run_count'],r['transition_count'],r['longest_run'],r['run_fraction']), (3,2,3,'1/2'))
    self.assertEqual(decode({'runs':r['runs']}),['1','1','1','0','0','1'])
 def test_float_loss(self):
    r=evaluate({'values':['999999999999','999999999998.999999999999','999999999999']})
    self.assertEqual(r['run_count'],3)
    self.assertEqual(r['transition_count'],2)
    self.assertEqual(decode({'runs':r['runs']}),r['values'])
 def test_max(self):
    a=['0','1']*128;r=evaluate({'values':a});self.assertEqual(r['run_count'],256);self.assertEqual(decode({'runs':r['runs']}),a)
    r=evaluate({'values':['0']*256});self.assertEqual((r['longest_run'],r['run_fraction']),(256,'1/256'))
 def test_invalid_values(self):
    for x in ([],['0']*257,[None],[True],['1/0'],['1e3'],['9999999999999']):
      with self.assertRaises(ValueError):evaluate({'values':x})
 def test_invalid_runs(self):
    base=evaluate({'values':['1','2']})['runs']
    for bad in ([{**base[0],'length':257}], [dict(base[0],start=1)], [base[0],dict(base[1],value='1')], [dict(base[0],value='1.0')], [dict(base[0],end=2)], [dict(base[0],value='1000000000001/3')]):
      with self.assertRaises(ValueError):decode({'runs':bad})
 def test_duplicate(self):
    with self.assertRaises(ValueError):load('{"values":["0"],"values":["1"]}')
