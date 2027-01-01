import unittest
from curve_gap import audit
class Test(unittest.TestCase):
 def test_gap(self):
  a=dict(points=[dict(x='0',y='0'),dict(x='1',y='2'),dict(x='2',y=None),dict(x='3',y='4'),dict(x='5',y='0')],queries=['0','0.5','1','1.5','2','2.5','3','4','5'])
  r=audit(a);self.assertEqual([q['value_exact'] for q in r['queries']],['0','1','2',None,None,None,'4','2','0']);self.assertEqual(r['summary']['coverage'],'3/5');self.assertEqual(r['summary']['known_area'],'5')
 def test_states_and_zero(self):
  a=dict(points=[dict(x='0'),dict(x='1',y=None),dict(x='2',y=' '),dict(x='3',y=False),dict(x='4',y='0')],queries=['4'])
  r=audit(a);self.assertEqual([x['state'] for x in r['points']],['absent','null','blank','invalid','observed']);self.assertIsNone(r['summary']['known_area']);self.assertEqual(r['queries'][0]['value_exact'],'0')
  r=audit(dict(points=[dict(x='0',y='0'),dict(x='1',y='0')],queries=[]));self.assertEqual(r['summary']['known_area'],'0')
 def test_refuse(self):
  for a in [dict(points=[dict(x='0',y=[]),dict(x='1',y='1')],queries=[]),dict(points=[dict(x='0'),dict(x='0')],queries=[]),dict(points=[dict(x='0'),dict(x='1')],queries=['2'])]:
   with self.assertRaises(ValueError):audit(a)
if __name__=='__main__':unittest.main()
