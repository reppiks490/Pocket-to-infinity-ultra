"""Paired, offline language-model comparison. Never sends prompts or data off host."""
from collections import Counter,defaultdict
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import platform
import statistics
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tests"))
from cpu_tasks import examples,SEED
from orbit_cpu.assets import REPO,REVISION,require
from orbit_cpu.client import Pilot
from orbit_cpu.host import model_or_none,reply,answer,scalar
from ultra.common import digest,Refusal

LIMIT=12


def timed(fn):
    t=time.monotonic_ns()
    value=fn()
    return value,round((time.monotonic_ns()-t)/1_000_000,3)


def score(completion,expected):
    result=answer(completion["text"])
    return dict(completion,parsed=str(result) if result is not None else None,
                outcome="NO_SINGLE_NUMBER" if result is None else "CORRECT" if result==Decimal(expected) else "INCORRECT")


def summary(records,kind):
    outcomes=Counter(r[kind]["outcome"] for r in records)
    timings=[r[kind]["ms"] for r in records]
    successes=outcomes["CORRECT"]
    completed=successes+outcomes["INCORRECT"]
    n=len(records)
    return dict(tasks=n,correct=successes,numeric_answers=completed,unanswered_or_error=n-completed,
        accuracy=successes/n,completion_rate=completed/n,failure_rate=(n-successes)/n,
        outcomes=dict(sorted(outcomes.items())),median_ms=statistics.median(timings),
        total_ms=round(sum(timings),3),provider_fees_usd=0,
        input_tokens=sum(r[kind].get("input_tokens",0) for r in records),
        output_tokens=sum(r[kind].get("output_tokens",0) for r in records))


def benchmark(folder,limit=LIMIT,decimal_only=False):
    fixture=(ROOT/"examples/orbit-cpu-benchmark.json").read_bytes()
    cases=json.loads(fixture)
    require(cases==examples() and len(cases)==60)
    initial=time.monotonic()
    model,load_ms=timed(lambda:model_or_none(folder))
    require(model is not None,"A verified model and an existing NumPy installation are required.")
    import numpy as np
    results=[]
    t=time.monotonic()
    with Pilot() as pilot:
        mcp_start=round((time.monotonic()-t)*1000,3)
        # Warm one unrelated completion. The two arms never reuse model KV caches.
        model.answer("What is the color of a clear sky? Use one word.",4)
        for index,c in enumerate(cases):
            request=c["request"]
            row=dict(id=c["id"],family=c["family"],expected=c["expected"],request_sha256=digest(request))
            # Balance which arm gets the first run. No demonstration answers or
            # correctness labels are passed to either the model or the planner.
            def direct():
                response,ms=timed(lambda:reply(model,request["task"],limit=limit,decimal_only=decimal_only))
                row["model"]=dict(score(response["completion"],c["expected"]),ms=ms)

            def aided():
                start=time.monotonic_ns()
                before=(pilot.sent,pilot.received)
                plan=pilot.review(request)
                row["plan_status"]=plan["status"]
                row["selected"]=plan.get("focus")
                row["expected_focus"]=c["permitted_focus"]
                # Authorization is limited to the exact synthetic workload and
                # predeclared local operations. No fallback to a known answer.
                status="UNSELECTED"
                checked=None
                if plan["status"]=="PLANNED" and plan["focus"]==c["permitted_focus"]:
                    try:
                        checked=pilot.compute(request,plan["review_sha256"],"bench-"+str(index))
                        scalar(checked["value"])
                    except (ValueError,Refusal):
                        checked=None
                        status="REFUSED"
                ms=round((time.monotonic_ns()-start)/1_000_000,3)
                row["mcp_request_bytes"]=pilot.sent-before[0]
                row["mcp_reply_bytes"]=pilot.received-before[1]
                if checked is not None:
                    value=scalar(checked["value"])
                    row["projection"]=dict(value=value,node_sha256=checked["node_sha256"],
                        result_sha256=checked["result_sha256"],steps=checked["steps"],ms=ms,
                        outcome="CORRECT" if Decimal(value)==Decimal(c["expected"]) else "INCORRECT")
                    response,elapsed=timed(lambda:reply(model,request["task"],checked,limit,decimal_only=decimal_only))
                    row["assisted"]=dict(score(response["completion"],c["expected"]),ms=round(ms+elapsed,3),
                        model_ms=elapsed)
                    pilot.forget(plan)
                else:
                    row["projection"]=dict(outcome=status,ms=ms)
                    row["assisted"]=dict(outcome=status,ms=ms)
            if (index%10+index//10)%2:
                direct();aided()
            else:
                aided();direct()
            results.append(row)
            if len(results)%10==0:
                print(f"{len(results)} paired tasks finished",file=sys.stderr,flush=True)
    group=defaultdict(list)
    for row in results:
        group[row["family"]].append(row)
    kinds=("model","assisted","projection")
    transitions=Counter((r["model"]["outcome"]=="CORRECT",r["assisted"]["outcome"]=="CORRECT") for r in results)
    return dict(host=REPO,model_revision=REVISION,python=platform.python_version(),numpy=np.__version__,
        seed=SEED,fixture_sha256=hashlib.sha256(fixture).hexdigest(),max_tokens=limit,
        output_grammar="decimal" if decimal_only else "free_text",
        runtime="NumPy FP32 inference over pinned BF16 data, greedy decoding, CPU",
        task_scope="Fixed synthetic numeric questions in ten families. Typed inputs and output paths are supplied to the assisted client. No autonomous extraction from prose.",
        scoring="Exactly one numeric occurrence in the completion, equal to the independent decimal answer. Explanatory text is allowed. Every non-success counts as a failure.",
        comparison="Same question and decoding. Assisted prompt adds only the checked local scalar. Projection reports the tool output separately. Model oracles never see expected answers.",
        timing="Warm wall clock per question. Assisted includes guide review, approval revalidation, execution and checked selection. Model and MCP startup shown separately. No provider, subscription, electricity or hardware estimates.",
        model_load_ms=load_ms,mcp_startup_ms=mcp_start,total_seconds=round(time.monotonic()-initial,3),
        network_calls=0,paid_calls=0,summary={k:summary(results,k) for k in kinds},
        paired=dict(improved=transitions[(False,True)],regressed=transitions[(True,False)],
            both_correct=transitions[(True,True)],both_failed=transitions[(False,False)]),
        by_family={g:{k:summary(rows,k)["correct"] for k in kinds} for g,rows in group.items()},
        cases=results)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_directory",type=Path)
    parser.add_argument("--run-reviewed-fixtures",action="store_true",required=True)
    parser.add_argument("--tokens",type=int,choices=(12,96),default=LIMIT)
    parser.add_argument("--decimal-only",action="store_true")
    args=parser.parse_args()
    print(json.dumps(benchmark(args.model_directory,args.tokens,args.decimal_only),ensure_ascii=False,allow_nan=False,indent=2))
