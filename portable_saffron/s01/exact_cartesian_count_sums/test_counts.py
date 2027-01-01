import unittest
from count_composition import compose
def d(a,b):return dict(left=[dict(value=str(x),count=str(n)) for x,n in a],right=[dict(value=str(x),count=str(n)) for x,n in b])
class Test(unittest.TestCase):
 def test_small(self):
  r=compose(d([(0,1),(1,2)],[(0,2),(1,1)]));self.assertEqual([v['count'] for v in r['bins']],['2','5','2']);self.assertEqual(r['total'],'9');self.assertEqual(r['mean'],'1');self.assertEqual(r['variance'],'4/9')
 def test_offset(self):
  k=10**18;r=compose(d([(k,1),(k+1,1)],[(-k,1)]));self.assertEqual([v['value'] for v in r['bins']],['0','1']);self.assertEqual(r['mean'],'1/2');self.assertTrue(r['left_float_value_collision'])
 def test_zero_and_order(self):
  a=[(4,0),(2,5),(-1,3)];b=[(1,1),(0,2)];r=compose(d(a,b));self.assertEqual(r,compose(d(list(reversed(a)),list(reversed(b)))));self.assertEqual(r['total'],'24')
 def test_max(self):
  r=compose(d([(i*32,10**12) for i in range(32)],[(i,10**12) for i in range(32)]));self.assertEqual(len(r['bins']),1024);self.assertEqual(r['total'],str(1024*10**24))
 def test_refusal(self):
  for a,b in [([],[(0,1)]),([(0,0)],[(0,1)]),([(0,-1)],[(0,1)]),([(0,1),(0,2)],[(0,1)]),([(i,1) for i in range(33)],[(0,1)])]:
   with self.assertRaises(ValueError):compose(d(a,b))
if __name__=='__main__':unittest.main()
