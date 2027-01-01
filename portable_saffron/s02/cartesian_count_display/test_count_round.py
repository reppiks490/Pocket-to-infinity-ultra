import unittest
from count_round import report
def d(a,b,k=0,mode='half_even'):
 return dict(data=dict(left=[dict(value=str(x),count=str(n)) for x,n in a],right=[dict(value=str(x),count=str(n)) for x,n in b]),digits=k,mode=mode)
class Test(unittest.TestCase):
 def test_thirds(self):
  r=report(d([(0,1),(1,1),(2,1)],[(0,1)]));self.assertEqual(r['independent_total_units'],99);self.assertEqual([x['allocated_units'] for x in r['bins']],['34','33','33']);self.assertEqual(r['allocated_total_units'],100)
 def test_tie(self):
  a=d([(0,1),(1,7)],[(0,1)],0,'half_even');r=report(a);self.assertEqual([x['independent_units'] for x in r['bins']],['12','88']);a['mode']='half_up';self.assertEqual([x['independent_units'] for x in report(a)['bins']],['13','88'])
 def test_max(self):
  r=report(d([(i*32,10**12) for i in range(32)],[(i,10**12) for i in range(32)],2));self.assertEqual(len(r['bins']),1024);self.assertEqual(r['allocated_total_units'],10000);self.assertEqual(r['bins'][-1]['cumulative_display'],'100.00')
 def test_refuse(self):
  for a in [d([(0,1)],[(0,1)],7),d([(0,1)],[(0,1)],0,'bad'),d([(0,0)],[(0,1)])]:
   with self.assertRaises(ValueError):report(a)
if __name__=='__main__':unittest.main()
