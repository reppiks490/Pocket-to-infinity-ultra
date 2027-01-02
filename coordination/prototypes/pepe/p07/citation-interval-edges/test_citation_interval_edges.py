import unittest,random
from datetime import date,timedelta
from citation_interval_edges import evaluate
def d(i):return (date(2024,2,24)+timedelta(days=i)).isoformat()
class T(unittest.TestCase):
 def test_exhaustive(self):
  intervals=[(i,j) for i in range(6) for j in range(i,6)]
  for a,b in intervals:
   for c,e in intervals:
    z=evaluate(dict(records=[dict(id="source",available_first=d(a),available_last=d(b),references=["target"]),dict(id="target",available_first=d(c),available_last=d(e),references=[])]))
    truth=[j<=i for i in range(a,b+1) for j in range(c,e+1)]
    expected="not_later_for_all" if all(truth) else "later_for_all" if not any(truth) else "ambiguous"
    self.assertEqual(z["edges"][0]["status"],expected)
 def test_unknown(self):
  z=evaluate(dict(records=[dict(id="S",available_first=None,available_last=None,references=["T","missing","T"]),dict(id="T",available_first=d(0),available_last=d(0),references=[])]));self.assertEqual(z["counts"]["unknown_interval"],1);self.assertEqual(z["counts"]["missing_target"],1)
 def test_self_reference(self):
  for b in [(d(0),d(4)),(d(2),d(2)),(None,None)]:
   z=evaluate(dict(records=[dict(id="same",available_first=b[0],available_last=b[1],references=["same","same"])]))
   self.assertEqual(z["edge_count"],1)
   self.assertEqual(z["edges"][0]["status"],"unknown_interval" if b[0] is None else "not_later_for_all")
 def test_refusals(self):
  r=dict(id="A",available_first=d(0),available_last=d(1),references=[])
  for a in ({},dict(records=[r]*2),dict(records=[dict(r,available_first=None)]),dict(records=[dict(r,available_first=d(2))]),dict(records=[dict(r,available_first="2024-02-30")]),dict(records=[dict(r,references=[1])]),dict(records=[dict(r,references=["B"]*65)]),dict(records=[dict(r,id="")])):
   with self.assertRaises(ValueError):evaluate(a)
