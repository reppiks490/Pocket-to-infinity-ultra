"""Fixed synthetic workloads. Answer keys are independent of Pocket and the language model."""
import datetime as dt
from decimal import Decimal
import json
from math import ceil,comb
from pathlib import Path
import random

SEED=122907
ROOT=Path(__file__).resolve().parents[1]


def examples():
    rng=random.Random(SEED)
    records=[]
    def case(family,task,args,selector,route,expected):
        records.append(dict(id=family+"-"+str(i+1),family=family,
            request=dict(task=task,inputs=args,path=selector),permitted_focus=route,expected=str(expected)))
    for i in range(6):
        n,k=[(5,2),(8,3),(12,4),(16,8),(27,4),(52,5)][i]
        case("combinations",f"How many combinations of {k} objects can be chosen from {n} distinct objects without regard to order?",
             dict(n=n,k=k),["combinations_exact"],"math.combinatorics_counts",comb(n,k))

        value,base=[("101",2),("27",8),("FF",16),("100101",2),("1B3",16),("7021",8)][i]
        case("radix",f"Convert the base {base} integer {value} to a decimal integer.",
             dict(value=value,from_base=base,to_base=10),["converted"],"math.integer_base_convert",int(value,base))

        inches=["1","2","3.5","12.25","17.8","104.75"][i]
        case("length",f"Convert {inches} inches to millimeters. Give the exact result to two decimal places.",
             dict(from_unit="in",to_unit="mm",value=inches,places=2),
             ["conversion","converted","display"],"recipe.unit_report",Decimal(inches)*Decimal("25.4"))

        words=["A silver bird sings", "We saw four children playing under an oak tree",
            "A small parcel went through two sorting stations and arrived on Friday",
            "The new library opens at noon on weekdays and closes its doors before sunset",
            "Every April we take a train across the valley to visit the orchard and count the trees",
            "When the rain stopped the team packed up their tools checked the bridge and took the long road back to town"]
        text=words[i]
        rate=[60,120,100,90,140,175][i]
        case("reading",f"At {rate} words per minute, how many seconds of reading time does the following text require, rounded up to a whole second? Text: {text}",
             dict(text=text,words_per_minute=rate),["seconds_rounded_up"],"text.reading_estimate",ceil(60*len(text.split())/rate))

        start=dt.date(2026,1+i,3+i)
        end=start+dt.timedelta(days=5+4*i)
        holiday=start+dt.timedelta(days=3)
        days=[start+dt.timedelta(days=j) for j in range((end-start).days+1)]
        case("calendar",f"Count business days from {start} through {end} inclusive. Exclude Saturday, Sunday and the holiday {holiday}.",
             dict(start=str(start),end=str(end),weekend=[5,6],holidays=[str(holiday)]),["business_days"],
             "calendar.business_days",sum(t.weekday()<5 and t!=holiday for t in days))

        count=4 if i<3 else 8
        actual=[rng.randint(8,20) for _ in range(count)]
        predicted=[v+rng.randint(-5,5) for v in actual]
        case("forecast",f"Find the mean absolute error (MAE) between actual {actual} and predicted {predicted}.",
             dict(actual=actual,predicted=predicted),["mae"],"ultra.validation.point",
             Decimal(sum(abs(a-b) for a,b in zip(actual,predicted)))/count)

        v=[[rng.randint(0,20) for _ in range(2+i%3)] for _ in range(3+i//2)]
        best=[max(values) for values in zip(*v)]
        regret=min(max(b-a for b,a in zip(best,row)) for row in v)
        case("regret",f"Find the smallest worst-case regret for these payoff rows {v}. Regret is the best in each column minus the entry. Return the minimum of the row maxima.",
             dict(payoffs=v),["value"],"decision.regret",regret)

        nodes=[chr(ord("A")+j) for j in range(4+i)]
        edges=[[nodes[j-1],nodes[j]] for j in range(1,len(nodes))]
        available=[[a,b] for j,a in enumerate(nodes) for b in nodes[j+2:]]
        extra=rng.sample(available,k=i)
        edges.extend(extra)
        case("graph",f"What is the cycle rank of this connected undirected simple graph with nodes {nodes} and edges {edges}? Use edges minus nodes plus one.",
             dict(diagram=dict(nodes=nodes,edges=edges)),["forest","cycle_rank"],"recipe.diagram_audit",len(extra))

        amounts=[rng.randint(1,90) for _ in range(4+i)]
        rows=[["A" if j%2==0 else "B",v] for j,v in enumerate(amounts)]
        csv="group,cost\n"+"\n".join(f"{a},{b}" for a,b in rows)
        case("csv",f"What is the sum of cost for group A only in this CSV?\n{csv}",
             dict(csv=csv,types=["text","integer"],group_by=["group"],measure="cost"),["groups",0,"sum"],
             "recipe.csv_summary",sum(amounts[::2]))

        intervals=[]
        for _ in range(3+i):
            opening=rng.randrange(16)
            intervals.append([opening,opening+rng.randint(2,9)])
        events=[dict(case=str(j),task="work",start=u,end=w,resource=None,row=j)
                for j,(u,w) in enumerate(intervals)]
        peak=max(sum(u<=t<w for u,w in intervals) for t in range(25))
        case("queue",f"What is the peak number of open cases in these timestamped events {intervals}? Each interval includes its start but excludes its end.",
             dict(events=events),["peak"],"process.work_in_progress",peak)
    return records


if __name__=="__main__":
    print(json.dumps(examples(),ensure_ascii=False,indent=2))
