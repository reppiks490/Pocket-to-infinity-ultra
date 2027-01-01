import unittest
from compatibility import evaluate
def r(id,d,p=0,m='half_even'):return dict(id=id,display=d,places=p,mode=m)
class Tests(unittest.TestCase):
 def test_nested(self):
  s=evaluate({'reports':[r('a','1'),r('b','1.2',1)]})['intersection'];self.assertEqual(s['status'],'interval');self.assertEqual((s['lower'],s['upper']),('23/20','5/4'));self.assertEqual(s['lower_binding_ids'],['b'])
 def test_singleton(self):
  s=evaluate({'reports':[r('a','0'),r('b','1',0,'half_up')]})['intersection'];self.assertEqual(s['status'],'point');self.assertEqual(s['lower'],'1/2');self.assertTrue(s['lower_closed'] and s['upper_closed'])
 def test_empty(self):
  s=evaluate({'reports':[r('a','0',0,'half_up'),r('b','1',0,'half_up')]})['intersection'];self.assertEqual(s['status'],'empty');self.assertEqual(s['lower'],s['upper']);self.assertFalse(s['upper_closed'])
  s=evaluate({'reports':[r('a','-2'),r('b','3')]})['intersection'];self.assertEqual(s['status'],'empty')
 def test_bound_and_binding(self):
  s=evaluate({'reports':[r(str(i),'0.00',2) for i in range(64)]})['intersection'];self.assertEqual(len(s['lower_binding_ids']),64);self.assertEqual(s['lower'],'-1/200')
 def test_refusal(self):
  for o in ({'reports':[]},{'reports':[r('a','1')]*2},{'reports':[r('a','-0')]},{'reports':[r(str(i),'0') for i in range(65)]},{'reports':[r('x y','0')]}):
   with self.assertRaises(ValueError):evaluate(o)
if __name__=='__main__':unittest.main()
