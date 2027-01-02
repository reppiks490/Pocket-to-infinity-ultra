import unittest,random
from datetime import date,timedelta
from monthly_recurrence import evaluate
class T(unittest.TestCase):
 def test_daily_reference(self):
  rng=random.Random(6080)
  for i in range(280):
   year=rng.randrange(1901,2099);a=date(year,rng.randrange(1,13),1)+timedelta(days=rng.randrange(28))
   if i%4==0:a=date(year,1,31)
   start=a+timedelta(days=rng.randrange(180));end=start+timedelta(days=rng.randrange(1000));k=rng.randrange(1,7);policy=rng.choice(("skip","clamp"))
   z=evaluate(dict(anchor=a.isoformat(),start=start.isoformat(),end=end.isoformat(),interval_months=k,missing_day_policy=policy))
   days=[]
   for j in range((end-start).days+1):
    d=start+timedelta(days=j);m=(d.year-a.year)*12+d.month-a.month
    if m%k:continue
    last=(d+timedelta(days=1)).month!=d.month
    if d.day==a.day or (policy=="clamp" and d.day<a.day and last):days.append(d.isoformat())
   self.assertEqual([q["date"] for q in z["occurrences"]],days)
 def test_leap(self):
  a=dict(anchor="2024-01-31",start="2024-02-01",end="2024-04-30",interval_months=1,missing_day_policy="clamp");z=evaluate(a);self.assertEqual([r["date"] for r in z["occurrences"]],["2024-02-29","2024-03-31","2024-04-30"]);self.assertEqual([r["date"] for r in evaluate(dict(a,missing_day_policy="skip"))["occurrences"]],["2024-03-31"])
 def test_invalid(self):
  a=dict(anchor="2024-01-31",start="2024-02-01",end="2024-04-30",interval_months=1,missing_day_policy="clamp")
  for b in ({},dict(a,anchor="2024-02-30"),dict(a,start="2023-01-01"),dict(a,end="2024-01-01"),dict(a,interval_months=True),dict(a,interval_months=25),dict(a,missing_day_policy="guess"),dict(a,end="2050-01-01")):
   with self.assertRaises(ValueError):evaluate(b)
