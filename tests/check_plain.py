"""Real question-only trials over stdio. No structured task arguments reach the planner."""
from collections import Counter
from datetime import date,timedelta
from decimal import Decimal
import argparse
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu.client import Pilot
from ultra.common import parse,digest,require,Refusal

SEED=318400
ALLOW={"math.combinatorics_counts","math.integer_base_convert","measure.convert","measure.significant_round",
       "calendar.business_days","calendar.business_offset","text.reading_estimate","text.unicode_inventory",
       "text.ari_readability","ultra.validation.point","decision.regret","diagram.forest_summary",
       "process.work_in_progress","table.sort_stable","table.parse_delimited","table.group_summary"}


def new_questions():
    """Independent expected answers, generated after the first reader was written."""
    rnd=random.Random(SEED)
    rows=[]
    def add(group,question,value,mode="number"):
        rows.append(dict(id=group+"-"+str(i),question=question,expected=str(value),comparison=mode))
    for i in range(1,7):
        n=rnd.randrange(10,20)
        k=rnd.randrange(1,6)
        add("subsets",f"Please calculate {n} choose {k}?",len(list(itertools.combinations(range(n),k))))
        add("orders",f"What is {n} permute {k}?",math.prod(range(n-k+1,n+1)))
        add("factorial",f"Compute {n}!",math.prod(range(1,n+1)))
        a=rnd.randint(20,5000)
        add("hex",f"Write base 10 number {a} as hexadecimal",format(a,"X"),"literal")
        add("binary",f"Convert {a:b} from base 2 into decimal",a)
        length=Decimal(rnd.randrange(-3000,1300))/100
        add("distance",f"Express {length} feet in cm, rounded to 3 decimals",
            (length*Decimal("30.48")).quantize(Decimal(".001")),"literal")
        temp=rnd.randint(-40,89)
        add("degrees",f"Change {temp} Celsius to Fahrenheit to one decimal place.",
            (Decimal(temp)*9/5+32).quantize(Decimal(".1")),"literal")
        scale=Decimal(rnd.randint(11011,88099))/100
        add("rounding",f"Round {scale} to four significant digits",scale.quantize(Decimal(".1")),"literal")
        weekday=date(2024+i,i,3)
        cut=weekday+timedelta(days=i+2)
        end=weekday+timedelta(days=7+i*3)
        days=[weekday+timedelta(days=v) for v in range((end-weekday).days+1)]
        add("workdays",f"How many working days between {weekday} and {end} except {cut}?",
            len([d for d in days if d!=cut and d.isoweekday()<=5]))
        back=[weekday-timedelta(days=v) for v in range(1,43)]
        add("offset",f"What date is {i+1} business days before {weekday} excluding {cut}?",
            [str(d) for d in back if d.isoweekday()<=5 and d!=cut][i],"literal")
        text=("Seven small places. "*i+"A short walk.")
        add("words",f"Count words: {text}",3*i+3)
        unicode_text="äAßÁ🇯🇵你好"*i
        add("unicode",f"Count code points: {unicode_text}",8*i)
        values=[rnd.randrange(-100,201) for _ in range(i+2)]
        actual=[rnd.randrange(-40,72) for _ in values]
        errors=[x-y for x,y in zip(actual,values)]
        add("rmse",f"Compute the RMSE for actuals {actual} vs estimates {values}",math.sqrt(statistics.mean(x*x for x in errors)),"near")
        add("bias",f"Bias actual {actual} forecast {values}",statistics.mean(errors),"near")
        add("median",f"Find the median of {values}",statistics.median(values))
        add("mean",f"What is the average of {values}?",statistics.mean(values),"near")
        add("list_min",f"Minimum of {values}",min(values))
        choices=[[rnd.randrange(-5,16) for _ in range(3)] for _ in range(i+2)]
        losses=[max(v[w]-candidate[w] for v in choices for w in range(3)) for candidate in choices]
        add("options",f"Minimax regret of payoff matrix: {choices}",min(losses))
        groups=[("North" if j%2==0 else "South",v) for j,v in enumerate(actual)]
        table="team,total\n"+"\n".join(f"{k},{v}" for k,v in groups)
        add("csv",f"Maximum of total where team = South in CSV:\n{table}",max(actual[1::2]))
        pairs=[[j*3,j*3+rnd.randrange(1,8)] for j in range(i+2)]
        add("intervals",f"Total case seconds across intervals: {pairs}",sum(b-a for a,b in pairs))
    require(len(rows)==120 and len({r["id"] for r in rows})==len(rows))
    return rows


def question_only():
    # Throw away all structured inputs, paths and focus labels here. No
    # generator, reference or approval field is imported by Pocket itself.
    return [dict(id=r["id"],question=r["request"]["task"],expected=r["expected"],comparison="number")
            for r in parse((ROOT/"examples/orbit-cpu-benchmark.json").read_bytes())]


def agrees(row,value):
    if row["comparison"]=="literal":
        return type(value) is str and value==row["expected"]
    if row["comparison"]=="near":
        return type(value) in (int,float) and math.isclose(float(row["expected"]),value,rel_tol=1e-12,abs_tol=1e-12)
    return type(value) in (str,int,float) and Decimal(str(value))==Decimal(row["expected"])


def evaluate(pilot,rows,width,tag):
    records=[]
    batches=[]
    started=time.monotonic()
    for first in range(0,len(rows),width):
        chunk=rows[first:first+width]
        # This is the entire language input. There is no fallback after a refusal.
        questions=[r["question"] for r in chunk]
        initial=pilot.sent,pilot.received
        t=time.monotonic_ns()
        plan=pilot.call("pocket_question",dict(questions=questions,budget=32768))
        require(plan["executed"]==0 and "inputs" not in plan)
        state=plan["status"]
        payload={}
        answers=[]
        if state=="PLANNED":
            require(plan["permission"]=="local_compute" and len(plan["questions"])==len(chunk))
            require(all(s["route"] in ALLOW for s in plan["steps"]))
            payload=pilot.call("pocket_apply",dict(plan_sha256=plan["plan_sha256"],
                request_id=tag+str(first),execute_authorized=True,budget=32768),allow_error=True)
            state=payload["status"]
            if state=="EXECUTED":
                require(not payload["replayed"] and digest(payload["result"])==payload["result_sha256"])
                answers=payload["result"]["answers"]
                require(len(answers)==len(chunk))
        elapsed=round((time.monotonic_ns()-t)*1e-6,3)
        batches.append(dict(first=first,questions=len(chunk),state=state,ms=elapsed,
            steps=len(payload.get("steps",[])),send_bytes=pilot.sent-initial[0],
            reply_bytes=pilot.received-initial[1],result_sha256=payload.get("result_sha256")))
        for j,row in enumerate(chunk):
            entry=dict(id=row["id"],expected=row["expected"],outcome=state)
            if answers:
                answer=answers[j]
                item=plan["questions"][j]
                require(answer["question_sha256"]==item["question_sha256"]==digest(questions[j]))
                require(answer["unit"]==item["unit"] and item["path"]==["answers",j,"value"])
                entry.update(value=answer["value"],route=item["route"],
                    outcome="CORRECT" if agrees(row,answer["value"]) else "INCORRECT")
            records.append(entry)
        if "plan_sha256" in plan:
            pilot.forget(plan)
    total_s=round(time.monotonic()-started,3)
    counts=Counter(r["outcome"] for r in records)
    n=len(rows)
    return dict(cases=n,questions_sha256=digest(rows),max_questions_per_approval=width,outcomes=dict(counts),
                accuracy=counts["CORRECT"]/n,failure_rate=1-counts["CORRECT"]/n,
                completion_rate=(counts["CORRECT"]+counts["INCORRECT"])/n,
                seconds_including_forget=total_s,median_batch_ms=statistics.median(b["ms"] for b in batches),
                batches=batches,results=records)


def main():
    proposed=new_questions()
    known=question_only()
    require(parse((ROOT/"examples/orbit-plain.json").read_bytes())==proposed)
    require(not set(c["question"] for c in proposed)&set(c["question"] for c in known))
    with Pilot() as client:
        single=evaluate(client,known,1,"single")
        batch=evaluate(client,proposed,8,"batch")
        control=client.call("pocket_question",{"questions":["3 choose 2","Transfer a payment"]})
        require(control["status"]=="NEEDS_CLARIFICATION" and "plan_sha256" not in control and not control["executed"])
    return dict(method="MCP stdio, literal questions only. No prefilled fields, path, route, expected answer or model in the request.",
        context="First 60 questions reused from the CPU comparison. Additional 120 synthetic cases from a separate generator in the supported language. No claim of general story problem or unseen accuracy.",
        seed=SEED,network_calls=0,paid_calls=0,provider_fees_usd=0,
        scoring="Integers and exact decimals by value, formatted strings by exact spelling. Bias, mean and RMSE use 1e-12 absolute or relative tolerance. All refusals count as failures.",
        known=single,additional=batch,invalid_batch_executed=0)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print-fixtures",action="store_true")
    parser.add_argument("--run-reviewed-fixtures",action="store_true")
    command=parser.parse_args()
    require(command.print_fixtures!=command.run_reviewed_fixtures)
    print(json.dumps(new_questions() if command.print_fixtures else main(),ensure_ascii=False,allow_nan=False,indent=2))
