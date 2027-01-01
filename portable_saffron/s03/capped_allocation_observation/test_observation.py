import unittest
from allocation_observation import audit
def row(id,w,lo,hi):return dict(id=id,weight=w,minimum=lo,maximum=hi)
def req(obs):return dict(plan=dict(total=12,rows=[row('A',8,1,3),row('B',2,2,9),row('C',1,0,9)]),observations=obs)
class Test(unittest.TestCase):
 def test_bounds(self):
  r=audit(req([dict(id='A',delivered=0),dict(id='B',delivered=8)]))
  s=r['summary'];self.assertEqual((s['known_shortfall'],s['shortfall_min'],s['shortfall_max'],s['known_surplus']),(3,3,5,1))
  self.assertEqual(s['observed_count'],2);self.assertEqual(s['known_delivered'],8)
 def test_states(self):
  a=dict(plan=dict(total=6,rows=[row(chr(65+i),1,0,3) for i in range(6)]),observations=[dict(id='A'),dict(id='B',delivered=None),dict(id='C',delivered=' '),dict(id='D',delivered=False),dict(id='E',delivered=0)])
  s=audit(a);self.assertEqual([x['state'] for x in s['rows']],['missing','null','blank','invalid','observed','absent'])
  self.assertEqual(s['summary']['known_delivered'],0);self.assertEqual(audit(req([]))['summary']['known_delivered'],None)
 def test_refuse(self):
  for obs in [[dict(id='X')],[dict(id='A'),dict(id='A')],[dict(id='A',delivered=[])],[dict(id='A',delivered='x'*129)],[dict(id='A',other=1)]]:
   with self.assertRaises(ValueError):audit(req(obs))
if __name__=='__main__':unittest.main()
