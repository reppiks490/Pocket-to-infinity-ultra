import unittest,random,itertools
from datetime import date,timedelta
from fractions import Fraction as F
from precipitation_spells import evaluate
class T(unittest.TestCase):
 def test_reference(self):
  rng=random.Random(8051);start=date(2024,2,20)
  for _ in range(220):
   n=rng.randrange(1,100);vs=[rng.choice([None,0,1,2,3,5]) for i in range(n)]
   rows=[dict(date=(start+timedelta(days=i)).isoformat(),mm=str(v) if v is not None else None) for i,v in enumerate(vs) if v is not None or rng.randrange(2)]
   rng.shuffle(rows)
   z=evaluate(dict(start=start.isoformat(),end=(start+timedelta(days=n-1)).isoformat(),threshold_mm="2",records=rows))
   es=["missing" if v is None else "wet" if v>=2 else "dry" for v in vs]
   runs=[(k,len(list(g))) for k,g in itertools.groupby(es)]
   self.assertEqual([(r["kind"],r["days"]) for r in z["spells"]],runs)
   self.assertEqual(z["counts"],{k:es.count(k) for k in ("missing","wet","dry")});self.assertEqual(F(z["observed_total_mm"]),sum(v for v in vs if v is not None))
 def test_decimal(self):
  z=evaluate(dict(start="2024-02-29",end="2024-03-01",threshold_mm="0.5",records=[dict(date="2024-02-29",mm="0.5")]))
  self.assertEqual(z["counts"],{"wet":1,"dry":0,"missing":1})
 def test_invalid(self):
  base=dict(start="2024-02-29",end="2024-03-01",threshold_mm="0.5",records=[])
  for a in ({},dict(base,start="2024-02-30"),dict(base,end="2026-03-01"),dict(base,threshold_mm="0"),dict(base,records=[dict(date="2024-02-29",mm="-1")]),dict(base,records=[dict(date="2024-02-29",mm="1")]*2),dict(base,records=[dict(date="2024-02-28",mm="1")]),dict(base,records=[dict(date="2024-02-29",mm=1)])):
   with self.assertRaises(ValueError):evaluate(a)
