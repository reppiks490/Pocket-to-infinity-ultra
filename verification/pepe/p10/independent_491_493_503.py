"""Separate reference oracles for three reviewed fixed local productivity candidates."""
import datetime as dt, csv,io,itertools,random,json
from fractions import Fraction as F
from rational_linear_system import solve
from workday_milestone_variance import evaluate
from literal_record_reconcile import reconcile
def determinant(a):
    if not a:return F(1)
    return sum((-1)**j*a[0][j]*determinant([r[:j]+r[j+1:] for r in a[1:]]) for j in range(len(a)))
def rank_minors(a):
    h,w=len(a),len(a[0])
    for k in range(min(h,w),0,-1):
        for rows in itertools.combinations(range(h),k):
            for cols in itertools.combinations(range(w),k):
                if determinant([[a[i][j] for j in cols] for i in rows]):return k
    return 0
def pair(f):return [f.numerator,f.denominator]
def linear():
    rng=random.Random(771);count=0
    for n in range(1,5):
        for j in range(40):
            a=[[F(rng.randint(-3,3),rng.randint(1,4)) for _ in range(n)] for _ in range(n)]
            if j%2==0:a[-1]=a[0][:] if n>1 else [F(0)]
            x=[F(rng.randint(-5,5),5) for _ in range(n)]
            b=[sum(F(v)*w for v,w in zip(row,x)) for row in a]
            if j%4==0:b[-1]+=1
            rank=rank_minors(a);aug_rank=rank_minors([row+[v] for row,v in zip(a,b)])
            r=solve({"matrix":[[pair(v) for v in row] for row in a],"rhs":[pair(v) for v in b]})
            expect="inconsistent" if aug_rank>rank else "non_unique" if rank<n else "unique"
            assert r["status"]==expect and r["rank"]==rank
            if expect=="unique":assert [sum(v*F(*z) for v,z in zip(row,r["solution"])) for row in a]==b
            else:assert r["solution"] is None
            count+=1
    return count
def workday():
    rng=random.Random(1729);count=0
    for year in (1,1600,1900,2000,2024,2099,9998):
        lo=dt.date(year,1,1);hi=lo+dt.timedelta(days=365);week=set(rng.sample(range(1,8),rng.randrange(1,8)));hol={lo+dt.timedelta(days=i) for i in rng.sample(range(366),16)}
        rows=[]
        for i in range(32):
            x,y=sorted(rng.sample(range(366),2))
            if i%2:x,y=y,x
            rows.append({"id":"M"+str(i),"baseline":str(lo+dt.timedelta(days=x)),"revised":str(lo+dt.timedelta(days=y))})
        r=evaluate({"start":str(lo),"end":str(hi),"weekdays":list(sorted(week)),"holidays":[str(x) for x in sorted(hol)],"milestones":rows})
        for row,output in zip(rows,r["milestones"]):
            x,y=map(dt.date.fromisoformat,(row["baseline"],row["revised"]));p,q=sorted((x,y));d=(q-p).days;k,rem=divmod(d,7)
            expected=k*len(week)+sum(((p.weekday()+i)%7+1) in week for i in range(1,rem+1))-sum(p<h<=q and h.isoweekday() in week for h in hol)
            expected*=1 if y>=x else -1
            assert output["workdays"]==expected and output["civil_days"]==(y-x).days;count+=1
        assert [int(x["workdays"]) for x in csv.DictReader(io.StringIO(r["csv"]))]==[x["workdays"] for x in r["milestones"]]
    return count
def records():
    absent=object();vals=[absent,None,False,True,0,1,-1,"0","","e\u0301","é","🐸"];count=0
    for a,b in itertools.product(vals,repeat=2):
        l={} if a is absent else {"x":a};r={} if b is absent else {"x":b};o=reconcile({"left":l,"right":r})
        if not l and not r:assert o["complete"] and not o["fields"]
        elif not l or not r:assert o["complete"] and o["uncontested"]=={**l,**r}
        elif json.dumps(a,ensure_ascii=False)==json.dumps(b,ensure_ascii=False):assert o["complete"] and o["uncontested"]==l
        else:assert not o["complete"] and not o["uncontested"] and o["fields"][0]["status"]=="conflict"
        count+=1
    return count
def refusals():
    bad=[
        (solve,{"matrix":[[[1,1],[0,1]],[[0,1],[1,1]]],"rhs":[[1,1],[0,-2]]}),
        (solve,{"matrix":[[[1,1]]],"rhs":[[1,True]]}),
        (evaluate,{"start":"2024-02-28","end":"2024-03-01","weekdays":[1,2,3,4,5],"holidays":["2024-02-27"],"milestones":[{"id":"M","baseline":"2024-02-28","revised":"2024-03-01"}]}),
        (evaluate,{"start":"2024-02-28","end":"2024-03-01","weekdays":[1,2,3,4,5],"holidays":[],"milestones":[{"id":"M","baseline":"2024-02-30","revised":"2024-03-01"}]}),
        (reconcile,{"left":{"a":2**53-1},"right":{"b":-2**53}}),
        (reconcile,{"left":{"a":"ok"},"right":{"b":{"value":None}}}),
    ]
    for f,a in bad:
        try:f(a)
        except ValueError:pass
        else:raise AssertionError("invalid candidate accepted")
    return len(bad)
if __name__=="__main__":
    print(json.dumps({"linear_determinant_minor_rank":linear(),"workday_week_cycle":workday(),"record_exhaustive_scalar_pairs":records(),"additional_refusals":refusals()}))
