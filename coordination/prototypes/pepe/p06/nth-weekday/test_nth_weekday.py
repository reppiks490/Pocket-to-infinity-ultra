import unittest,random
from datetime import date,timedelta
from nth_weekday import evaluate
class T(unittest.TestCase):
 def test_independent_enumeration(self):
  rng=random.Random(161620)
  for i in range(384):
   a=date(rng.randrange(1900,2100),rng.randrange(1,13),rng.randrange(1,29));s=a+timedelta(days=rng.randrange(90));e=s+timedelta(days=rng.randrange(900));k=rng.randrange(1,7);w=rng.randrange(7);n=rng.randrange(1,6)
   q=dict(anchor=a.isoformat(),start=s.isoformat(),end=e.isoformat(),interval_months=k,weekday=w,ordinal=n)
   z=evaluate(q);wanted=[];skips=[]
   m=date(s.year,s.month,1)
   while m<=e:
    offset=(m.year-a.year)*12+m.month-a.month
    days=[];d=m
    while d.month==m.month:
     if d.weekday()==w:days.append(d)
     d+=timedelta(days=1)
    if offset%k==0:
     if len(days)<n:skips.append((m.year,m.month))
     elif s<=days[n-1]<=e:wanted.append(dict(date=days[n-1].isoformat(),month_index=offset//k))
    m=d
   self.assertEqual(wanted,z["occurrences"]);self.assertEqual(skips,[(r["year"],r["month"]) for r in z["skipped_months"]])
 def test_known(self):
  a=dict(anchor="2024-01-01",start="2024-01-01",end="2024-04-30",interval_months=1,weekday=0,ordinal=5)
  z=evaluate(a);self.assertEqual([r["date"] for r in z["occurrences"]],["2024-01-29","2024-04-29"]);self.assertEqual([(r["year"],r["month"]) for r in z["skipped_months"]],[(2024,2),(2024,3)])
 def test_refusals(self):
  a=dict(anchor="2024-01-01",start="2024-01-01",end="2024-04-30",interval_months=1,weekday=0,ordinal=5)
  for b in ({},dict(a,weekday=True),dict(a,weekday=7),dict(a,ordinal=0),dict(a,ordinal=6),dict(a,interval_months=25),dict(a,start="2023-01-01"),dict(a,end="2050-01-01")):
   with self.assertRaises(ValueError):evaluate(b)
