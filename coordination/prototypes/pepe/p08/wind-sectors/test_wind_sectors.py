import unittest,random
from fractions import Fraction as F
from wind_sectors import evaluate
class T(unittest.TestCase):
 def test_reference(self):
  r=random.Random(8052)
  for _ in range(240):
   n=r.choice([4,8,12,16,24,36]);th=r.randrange(1,12);rows=[];s=[[] for i in range(n)];calm=[];missing=0
   for j in range(r.randrange(1,160)):
    d=r.choice([None,r.randrange(3600)]);v=r.choice([None,r.randrange(20)]);rows.append(dict(direction_tenths_deg=d,speed_mps=str(v) if v is not None else None))
    if v is None:missing+=1;continue
    if v<th:calm.append(v);continue
    if d is None:missing+=1;continue
    # Reference exact centered circular intervals, left-inclusive.
    choices=[i for i in range(n) if -F(1800,n)<=((F(d)-F(3600*i,n)+1800)%3600)-1800<F(1800,n)]
    self.assertEqual(len(choices),1);s[choices[0]].append(v)
   z=evaluate(dict(sectors=n,calm_below_mps=str(th),records=rows));self.assertEqual((z["calm"],z["missing"]),(len(calm),missing));self.assertEqual(F(z["calm_total_mps"]),sum(calm))
   for w,vs in zip(z["sectors"],s):
    self.assertEqual(w["count"],len(vs));self.assertEqual(F(w["total_mps"]),sum(vs));self.assertEqual(w["mean_mps"],str(F(sum(vs),len(vs))) if vs else None)
 def test_boundary(self):
  rows=[dict(direction_tenths_deg=d,speed_mps="1") for d in (0,449,450,3149,3150,3599)]
  z=evaluate(dict(sectors=4,calm_below_mps="1",records=rows));self.assertEqual([v["count"] for v in z["sectors"]],[4,1,0,1])
 def test_invalid(self):
  base=dict(sectors=4,calm_below_mps="1",records=[])
  for a in ({},dict(base,sectors=True),dict(base,sectors=5),dict(base,calm_below_mps="0"),dict(base,records=[dict(direction_tenths_deg=3600,speed_mps="1")]),dict(base,records=[dict(direction_tenths_deg=True,speed_mps="1")]),dict(base,records=[dict(direction_tenths_deg=0,speed_mps="-1")]),dict(base,records=[dict(direction_tenths_deg=0,speed_mps=1)])):
   with self.assertRaises(ValueError):evaluate(a)
