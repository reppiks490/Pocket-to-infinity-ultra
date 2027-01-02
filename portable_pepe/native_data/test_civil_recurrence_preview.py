import unittest,random,datetime as dt,csv,io
from civil_recurrence_preview import evaluate
def cfg(**kw):
 a={"anchor":"2026-12-28","start":"2027-01-01","end":"2027-02-28","interval_weeks":2,"weekdays":[1,5],"exclude":[],"include":[]};a.update(kw);return a
class Test(unittest.TestCase):
 def test_example(self):
  r=evaluate(cfg(exclude=["2027-01-01"],include=["2027-01-02"]))
  self.assertEqual([x["date"] for x in r["preview"]],["2027-01-02","2027-01-11","2027-01-15","2027-01-25","2027-01-29","2027-02-08","2027-02-12","2027-02-22","2027-02-26"])
  self.assertEqual(list(csv.DictReader(io.StringIO(r["csv"]))),r["preview"])
 def test_random(self):
  rng=random.Random(605);D=dt.timedelta
  for _ in range(512):
   anchor=dt.date(2024,1,1)+D(days=rng.randrange(730));start=anchor+D(days=rng.randrange(90));end=start+D(days=rng.randrange(120));k=rng.randrange(1,9);week=rng.sample(list(range(1,8)),rng.randrange(1,8))
   # Independently generate active weeks from anchor Monday and selected weekday slots.
   dates=[];m=anchor-D(days=anchor.weekday())
   while m<=end:
    for j in week:
     x=m+D(days=j-1)
     if start<=x<=end:dates.append(x)
    m+=D(weeks=k)
   want=[v.isoformat() for v in sorted(dates)]
   r=evaluate(cfg(anchor=anchor.isoformat(),start=start.isoformat(),end=end.isoformat(),interval_weeks=k,weekdays=week))
   self.assertEqual([x["date"] for x in r["preview"]],want)
   self.assertEqual(r["count"],len(want))
 def test_refusals(self):
  for x in [cfg(interval_weeks=0),cfg(weekdays=[1,1]),cfg(exclude=["2027-01-02"]),cfg(include=["2027-01-01"]),cfg(exclude=["2027-01-01"],include=["2027-01-01"]),cfg(start="2027-03-01"),cfg(anchor="2027-01-02"),cfg(end="2027-02-29"),cfg(include=["2027-03-01"]),cfg(weekdays=[True])]:
   with self.assertRaises(ValueError):evaluate(x)
if __name__=="__main__":unittest.main()
