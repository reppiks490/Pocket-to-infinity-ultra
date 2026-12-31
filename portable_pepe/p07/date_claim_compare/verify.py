import datetime as dt,random,json
from date_claim_compare import reconcile
rng=random.Random(171);pos=neg=0
days=[dt.date(2024,1,1)+dt.timedelta(days=i) for i in range(366)]
vals=[None,"2024"]+[f"2024-{m:02}" for m in range(1,13)]+[d.isoformat() for d in days]
for _ in range(200):
    observed=rng.sample(vals,3)
    rows=[{"identity":"synthetic-A","event":"print","source":str(j),"date":v} for j,v in enumerate(observed)]
    r=reconcile({"claims":rows})["groups"][0]
    sets=[{d.isoformat() for d in days if d.isoformat().startswith(x)} for x in observed if x is not None]
    overlap=set.intersection(*sets) if sets else set()
    assert r["possible_intersection"]==([min(overlap),max(overlap)] if overlap else None)
    assert r["verified_publication_date"] is None
    assert r["missing_date_count"]==observed.count(None)
    pos+=1
one={"identity":"I","event":"print","source":"X","date":"9999"}
x=reconcile({"claims":[one,dict(one,event="online",date="0001-01-01"),dict(one,source="Y",date=None)]})
assert len(x["groups"])==2 and x["groups"][1]["possible_intersection"]==["9999-01-01","9999-12-31"];pos+=1
for bad in [[],[dict(one,date="2023-02-29")],[dict(one,date="0000")],[dict(one,date="2024-2")],[dict(one,date="2024-13")],[one,one],[dict(one,event="")],[dict(one,date=2024)]]:
    try:reconcile({"claims":bad})
    except ValueError:neg+=1
    else:raise AssertionError
print(json.dumps({"positive":pos,"refusals":neg,"seed":171}))
