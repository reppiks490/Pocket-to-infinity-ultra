import unittest
from datetime import date,timedelta
from retail_calendar import evaluate
class T(unittest.TestCase):
 def test_full_days(self):
  for start in (date(2024,2,29),date(2025,12,29),date(2000,1,1)):
   for w in (52,53):
    # Independent weekly labels via explicit quarter pattern.
    labels=[(q*3+p+1,q+1) for q in range(4) for p,l in enumerate((4,4,5)) for _ in range(l)]
    if w==53:labels.append((12,4))
    dates=[(start+timedelta(days=i)).isoformat() for i in range(7*w)]
    # Calls bounded to 366 inputs, including 53-week year.
    out=[]
    for i in range(0,len(dates),180):
     r=evaluate(dict(year_start=start.isoformat(),weeks=w,dates=dates[i:i+180]));out.extend(r["mappings"])
    self.assertEqual(len(out),7*w)
    for i,z in enumerate(out):
     self.assertEqual((z["period"],z["quarter"]),labels[i//7]);self.assertEqual(z["week"],i//7+1)
     self.assertEqual(z["day_of_week"],i%7+1)
 def test_empty(self):
  z=evaluate(dict(year_start="2024-02-29",weeks=53,dates=[]));self.assertEqual(z["periods"][-1]["last_week"],53)
 def test_invalid(self):
  for a in ({},dict(year_start="2024-02-30",weeks=52,dates=[]),dict(year_start="2024-01-01",weeks=True,dates=[]),dict(year_start="2024-01-01",weeks=54,dates=[]),dict(year_start="2024-01-01",weeks=52,dates=["2023-12-31"]),dict(year_start="9999-12-31",weeks=52,dates=[]),dict(year_start="2024-01-01",weeks=52,dates=["2024-01-01"]*367),dict(year_start="2024-1-1",weeks=52,dates=[])):
   with self.assertRaises(ValueError):evaluate(a)
