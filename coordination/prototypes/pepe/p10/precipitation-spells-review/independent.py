from precipitation_spells import evaluate
from datetime import date,timedelta
from fractions import Fraction as F
import random,json,hashlib
r=random.Random(102817); days=0; spell_count=0
for case in range(384):
 d=date(2024 if case%2==0 else 2025,2,1)+timedelta(days=r.randrange(30))
 n=r.randrange(1,367);th=r.randrange(1,500)
 vs=[r.choice([None,0,th,th-1,th+1,r.randrange(1000)]) for _ in range(n)]
 dec=lambda x: f"{x//100}.{x%100:02d}"
 rows=[dict(date=(d+timedelta(days=i)).isoformat(),mm=None if v is None else dec(v)) for i,v in enumerate(vs) if v is not None or r.randrange(2)]
 r.shuffle(rows)
 a=dict(start=d.isoformat(),end=(d+timedelta(days=n-1)).isoformat(),threshold_mm=dec(th),records=rows)
 z=evaluate(a);labels=[0 if v is None else 1 if v<th else 2 for v in vs];kinds=["missing","dry","wet"]
 cuts=[0]+[i for i in range(1,n) if labels[i]!=labels[i-1]]+[n]
 expected=[dict(kind=kinds[labels[i]],start=(d+timedelta(days=i)).isoformat(),end=(d+timedelta(days=j-1)).isoformat(),days=j-i,total_mm=None if labels[i]==0 else str(F(sum(vs[i:j]),100))) for i,j in zip(cuts,cuts[1:])]
 assert z["spells"]==expected
 assert z["counts"]=={k:labels.count(i) for i,k in enumerate(kinds)}
 assert z["days"]==n and F(z["observed_total_mm"])==F(sum(v for v in vs if v is not None),100)
 days+=n;spell_count+=len(expected)
base=dict(start="2024-02-29",end="2024-03-01",threshold_mm="0.50",records=[])
bad=[{},dict(base,start="2024-02-30"),dict(base,end="2026-01-01"),dict(base,threshold_mm="0"),dict(base,records=[dict(date="2024-02-29",mm="-1")]),dict(base,records=[dict(date="2024-02-29",mm="1")]*2),dict(base,records=[dict(date="2024-02-28",mm="1")]),dict(base,records=[dict(date="2024-02-29",mm=1)])]
for a in bad:
 try:evaluate(a)
 except ValueError:continue
 raise AssertionError("invalid accepted")
print(json.dumps(dict(calendars=384,days=days,spells=spell_count,refusals=len(bad),source_sha256=hashlib.sha256(open("precipitation_spells.py","rb").read()).hexdigest(),test_sha256=hashlib.sha256(open("test_precipitation_spells.py","rb").read()).hexdigest())))
