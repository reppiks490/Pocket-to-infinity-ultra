import random,json
from gauge_intervals import audit
rng=random.Random(302);pos=neg=0
for _ in range(180):
    t=0;v=0;rows=[{"second":t,"epoch":"E0","cumulative_micrometres":v}];e=0;expected=0;secs=0;counts={k:0 for k in ("observed","gap","missing","epoch_change","decrease")}
    for j in range(1,30):
        step=rng.randint(1,10);t+=step;kind=rng.randrange(6)
        prev=rows[-1]["cumulative_micrometres"]
        if kind==0:e+=1;v=rng.randint(0,10)
        elif kind==1:v=None
        elif kind==2:v=max(0,(prev or 0)-3)
        else:v=(prev or 0)+rng.randrange(10)
        if kind==0:k="epoch_change"
        elif v is None or prev is None:k="missing"
        elif step>5:k="gap"
        elif v<prev:k="decrease"
        else:k="observed";expected+=v-prev;secs+=step
        counts[k]+=1;rows.append({"second":t,"epoch":f"E{e}","cumulative_micrometres":v})
    r=audit({"samples":rows,"max_gap_seconds":5})
    assert r["observed_micrometres"]==expected and r["interval_counts"]==counts and r["observed_seconds"]==secs
    assert r["window_seconds"]==t and sum(counts.values())==29
    pos+=1
good=[{"second":0,"epoch":"A","cumulative_micrometres":0},{"second":1,"epoch":"A","cumulative_micrometres":0}]
assert audit({"samples":good,"max_gap_seconds":1})["complete_within_supplied_window"];pos+=1
for rows,lim in [([],1),(good,0),(good,True),([good[0],good[0]],1),([good[0],dict(good[1],cumulative_micrometres=-1)],1),([good[0],dict(good[1],cumulative_micrometres=False)],1),([good[0],dict(good[1],epoch="")],1),([good[0],dict(good[1],second=315360001)],1)]:
    try:audit({"samples":rows,"max_gap_seconds":lim})
    except ValueError:neg+=1
    else:raise AssertionError
print(json.dumps({"positive":pos,"refusals":neg,"seed":302}))
