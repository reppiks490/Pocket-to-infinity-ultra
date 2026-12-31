import calendar, csv, datetime as dt, io, random, unittest
from workday_milestone_variance import evaluate
def fixture():
    return {"start":"2024-02-20","end":"2024-03-15","weekdays":[1,2,3,4,5],"holidays":["2024-02-29","2024-03-04"],"milestones":[{"id":"A","baseline":"2024-02-28","revised":"2024-03-05"}]}
class Tests(unittest.TestCase):
    def test_known(self):
        a=fixture();a["milestones"] += [{"id":"B","baseline":"2024-03-05","revised":"2024-02-28"},{"id":"C","baseline":"2024-03-02","revised":"2024-03-03"},{"id":"D","baseline":"2024-02-29","revised":"2024-02-29"}]
        r=evaluate(a)
        self.assertEqual([(x["civil_days"],x["workdays"]) for x in r["milestones"]],[(6,2),(-6,-2),(1,0),(0,0)])
        self.assertFalse(r["milestones"][3]["baseline_workday"])
        self.assertEqual(len(list(csv.DictReader(io.StringIO(r["csv"])))),4)
    def test_random_independent(self):
        rng=random.Random(612)
        for year in [1900,2000,2024,2100]:
            dates=[dt.date(year,m,d) for m in range(1,13) for d in range(1,calendar.monthrange(year,m)[1]+1)]
            for _ in range(8):
                week=rng.sample(range(1,8),rng.randint(1,7));closed=set(rng.sample(dates,15))
                work=[d for d in dates if d.weekday()+1 in week and d not in closed]
                pairs=[rng.choices(dates,k=2) for _ in range(16)]
                a={"start":str(dates[0]),"end":str(dates[-1]),"weekdays":week,"holidays":list(map(str,sorted(closed))),"milestones":[{"id":"M"+str(i),"baseline":str(x),"revised":str(y)} for i,(x,y) in enumerate(pairs)]}
                result=evaluate(a)
                for row,(x,y) in zip(result["milestones"],pairs):
                    sign=1 if y>=x else -1
                    self.assertEqual(row["workdays"],sign*sum(min(x,y)<d<=max(x,y) for d in work))
                    self.assertEqual(row["civil_days"],(y-x).days)
                    self.assertEqual((row["baseline_workday"],row["revised_workday"]),(x in work,y in work))
                self.assertEqual(len(list(csv.DictReader(io.StringIO(result["csv"])))),16)
        print("Independent milestone date comparisons: 512")
    def test_limits(self):
        a={"start":"9999-12-30","end":"9999-12-31","weekdays":[1,2,3,4,5,6,7],"holidays":[],"milestones":[{"id":"X","baseline":"9999-12-30","revised":"9999-12-31"}]}
        self.assertEqual(evaluate(a)["milestones"][0]["workdays"],1)
        a["start"]="0001-01-01"
        with self.assertRaises(ValueError):evaluate(a)
    def test_refusals(self):
        a=fixture(); cases=[None,{},dict(a,weekdays=[True]),dict(a,weekdays=[1,1]),dict(a,weekdays=[]),dict(a,weekdays=[8]),dict(a,holidays=["2024-02-30"]),dict(a,holidays=["2024-02-29"]*2),dict(a,holidays=["2024-01-01"]),dict(a,start="2024-2-20"),dict(a,end="2024-01-01"),dict(a,milestones=[]),dict(a,milestones=a["milestones"]*2),dict(a,milestones=[{"id":"=1+1","baseline":"2024-02-28","revised":"2024-03-05"}]),dict(a,milestones=[{"id":"A","baseline":"2024-01-01","revised":"2024-03-05"}])]
        for c in cases:
            with self.assertRaises(ValueError):evaluate(c)
        print("Refusals:",len(cases)+1)
if __name__=="__main__": unittest.main()
