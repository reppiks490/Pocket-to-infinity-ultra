import unittest
from poly_round import report
class Test(unittest.TestCase):
 def d(self,mode='half_even',digits=0,tol='1/2'):
  return {'data':{'points':[{'x':'-1','y':'-1'},{'x':'1','y':'1'}],'queries':['-1/2','1/2','1/3','2']},'digits':digits,'mode':mode,'tolerance':tol}
 def test_ties(self):
  a=report(self.d());b=report(self.d('half_up'));self.assertEqual([x['display']for x in a['queries']],['0','0','0',None]);self.assertEqual([x['display']for x in b['queries']],['-1','1','0',None])
 def test_residual(self):
  a=report(self.d(digits=2,tol='1/1000'));q=a['queries'][2];self.assertEqual((q['display'],q['residual'],q['within_tolerance']),('0.33','-1/300',False));self.assertIsNone(a['queries'][-1]['within_tolerance'])
 def test_max(self):
  d=self.d(digits=18);d['data']['queries']=['1/3']*64;a=report(d);self.assertEqual(len(a['queries']),64);self.assertEqual(a['queries'][0]['display'],'0.333333333333333333')
 def test_refusals(self):
  for d in [self.d(digits=19),self.d(mode='up'),self.d(tol='-1')]:
   with self.assertRaises(ValueError):report(d)
