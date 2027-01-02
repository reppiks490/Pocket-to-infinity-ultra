import unittest
from row_budget import plan,load
def d(rows,h=1,L=127,U=250000):return dict(header_units=h,row_units=rows,row_limit=L,unit_limit=U)
class Test(unittest.TestCase):
 def test_text(self):
  r=plan(d([4000]*63));self.assertEqual([x['data_rows'] for x in r['parts']],[62,1]);self.assertEqual(r['parts'][0]['reason'],'units')
 def test_rows(self):
  r=plan(d([0]*128));self.assertEqual([x['data_rows'] for x in r['parts']],[127,1]);self.assertEqual(r['parts'][0]['reason'],'rows')
 def test_both(self):
  r=plan(d([4,4,1],h=1,L=2,U=9));self.assertEqual(r['parts'][0]['reason'],'rows+units');self.assertEqual(r['parts'][0]['literal_units'],9)
 def test_zero_boundary(self):
  r=plan(d([4,0,0,1],h=1,L=3,U=5));self.assertEqual([x['data_rows'] for x in r['parts']],[3,1]);self.assertEqual(r['total_literal_units'],7)
 def test_max(self):
  r=plan(d([131072]*512,h=100));self.assertEqual(r['part_count'],512);self.assertEqual(r['total_literal_units'],512*131172);self.assertEqual(r['parts'][-1]['end_exclusive'],512)
 def test_refusal(self):
  for a in ({},d([]),d([True]),d([1],L=128),d([1],U=250001),d([131073]),d([1],h=5,U=5),d([0]*513)):
   with self.assertRaises(ValueError):plan(a)
  with self.assertRaises(ValueError):load('{"header_units":0,"header_units":1}')
if __name__=='__main__':unittest.main()
