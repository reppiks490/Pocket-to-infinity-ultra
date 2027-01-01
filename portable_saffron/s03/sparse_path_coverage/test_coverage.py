import unittest
from path_coverage import audit
def d(p,closed=False):return dict(points=p,closed=closed,digits=8)
def pt(x,y):return dict(x=x,y=y)
class TestCoverage(unittest.TestCase):
 def test_gap(self):
  r=audit(d([pt('0','0'),pt('3','4'),pt(None,'7'),pt('7','7'),pt('10','11')]))
  self.assertEqual(r['coverage']['segments'],'1/2');self.assertEqual(r['known_length']['lower'],'10');self.assertIsNone(r['complete_length']);self.assertEqual([x['status'] for x in r['segments']],['measured','unavailable','unavailable','measured'])
 def test_closed(self):
  r=audit(d([pt('0','0'),pt('3','4'),pt('3','0')],True));self.assertEqual(r['complete_length']['upper'],'12');self.assertEqual(r['coverage']['segments'],'1')
 def test_states(self):
  r=audit(d([{},pt('','0'),pt(False,'0'),pt(None,'NaN')]))
  self.assertEqual(r['points'][0]['x']['state'],'absent');self.assertEqual(r['points'][1]['x']['state'],'blank');self.assertEqual(r['points'][2]['x']['state'],'invalid');self.assertEqual(r['points'][3]['x']['state'],'null');self.assertEqual(r['points'][1]['y']['state'],'observed');self.assertEqual(r['known_length']['lower'],'0');self.assertIsNone(r['complete_length'])
 def test_zero_and_limits(self):
  r=audit(d([pt('0','0'),pt('0','0')]));self.assertEqual(r['segments'][0]['status'],'invalid_zero_edge');self.assertIsNone(r['complete_length'])
  for x in [d([{}]),d([{},{}],True),d([{'z':'1'},{}])]:
   with self.assertRaises(ValueError):audit(x)
if __name__=='__main__':unittest.main()
