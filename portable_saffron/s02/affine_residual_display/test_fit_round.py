import unittest
from fit_round import display
def data(ys,checks=(),digits=0,mode='half_even',tol='0'):
 return dict(data=dict(rows=[dict(x=str(i),y=str(y),role='fit') for i,y in enumerate(ys)]+[dict(x=str(x),y=str(y),role='check') for x,y in checks],tolerance=tol),digits=digits,mode=mode)
class Test(unittest.TestCase):
 def test_conserved(self):
  r=display(data([0,2,1]));self.assertEqual(r['balanced_fit_units'],0);self.assertEqual(r['independent_fit_units'],1);self.assertEqual(sum(int(v['balanced_units']) for v in r['rows'] if v['role']=='fit'),0);self.assertEqual(r['exact_fit_residual_sum'],'0')
 def test_display_flip(self):
  r=display(data([0,1],[(0,'0.104')],2,tol='0.10'));v=r['rows'][-1];self.assertFalse(v['exact_within']);self.assertTrue(v['rounded_within']);self.assertTrue(v['display_disagrees']);self.assertEqual(v['balanced_units'],None)
 def test_signed_ties(self):
  for mode,expected in [('half_even','-2'),('half_up','-3')]:
   r=display(data([0,1],[(0,'-2.5')],mode=mode));self.assertEqual(r['rows'][-1]['independent_units'],expected)
 def test_refuse(self):
  for a in [data([0,1],digits=19),data([0,1],mode='unknown'),data([1])]:
   with self.assertRaises(ValueError):display(a)
if __name__=='__main__':unittest.main()
