"""Deterministic paired comparison with known release dates, a fixed forecast policy and no provider."""
from pathlib import Path
import random
import statistics as stats
import sys
import time
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ultra.common import require, digest
from ultra.runtime import Runtime, STUDY


def episode(rng,scenario):
    truth, first = [], []
    predictions = [[],[],[]]
    for t in range(48):
        center = 80 + .2*t + (0, 3, -1, 4, -3, -5)[t%6]
        final = round(center + rng.gauss(0,1),4)
        truth.append(final)
        first.append(round(final+rng.gauss(0,.65),4))
        best = 0 if scenario=="stable" else (t//24 if scenario=="switch" else t%3)
        for i,row in enumerate(predictions):
            scale = 1 if best==i or scenario=="exchangeable" else 5
            row.append(round(center+rng.gauss(0,scale),4))
    return dict(first=first,final=truth,predictions=predictions)


def benchmark():
    seed = 81599
    rng = random.Random(seed)
    rt = Runtime()
    records = []
    for condition in ("stable","switch","exchangeable","rotating"):
        for i in range(16):
            data = episode(rng,condition)
            final = data["final"]
            t = time.perf_counter()
            baseline = list(map(stats.fmean,zip(*data["predictions"])))
            before = stats.fmean(abs(y-p) for y,p in zip(final,baseline))
            a_ms = 1000*(time.perf_counter()-t)
            fields = dict(data,baseline=baseline,block=4,delay=2,rate=.05,draws=200,seed=i+2000)
            t = time.perf_counter()
            p = rt.call(STUDY,fields,"plan")
            r = rt.call(STUDY,fields,"execute")
            b_ms = 1000*(time.perf_counter()-t)
            require(r["status"]=="EXECUTED" and p["plan_sha256"]==r["plan_sha256"])
            result = r["result"]
            # Independent direct recomputation of delayed absolute-loss weights.
            import math
            oracle = []
            for j in range(len(final)):
                w = [math.exp(-.05*sum(abs(y-v) for y,v in zip(data["first"][:max(j-1,0)],row)))
                     for row in data["predictions"]]
                oracle.append(sum(k*row[j] for k,row in zip(w,data["predictions"]))/sum(w))
            after = stats.fmean(abs(y-x) for y,x in zip(final,oracle))
            require(abs((before-after)-result["revision"]["final_gain"]) < 1e-10)
            # Every panel includes target revisions 5 ticks later, first publication 1 tick later.
            releases = [dict(period=j,known_at=j+d,value=value)
                        for d,s in [(1,data["first"]),(5,final)] for j,value in enumerate(s)]
            cutoffs = list(range(1,49))
            snapshot = rt.call("research.vintages",dict(releases=releases,cutoffs=cutoffs),"execute")["result"]
            matched = 0
            for j in range(48):
                matched += snapshot["snapshots"][j][j]==data["first"][j]
                require(snapshot["release_times"][j][j]==j+1)
            require(matched==48)
            records.append(dict(scenario=condition,index=i,input_sha256=digest(fields),result_sha256=digest(result),
                                fixed_mae=before,adaptive_mae=after,baseline_ms=a_ms,review_ms=b_ms,
                                as_of_correct=matched,p_adjusted=result["selection"]["adjusted_p"]))
    def summarize(group):
        return dict(completed=len(group),fixed_mae=stats.fmean(r["fixed_mae"] for r in group),
                    adaptive_mae=stats.fmean(r["adaptive_mae"] for r in group),
                    adaptive_wins=sum(r["adaptive_mae"] < r["fixed_mae"] for r in group),
                    median_fixed_ms=stats.median(r["baseline_ms"] for r in group),
                    median_full_review_ms=stats.median(r["review_ms"] for r in group))
    return dict(seed=seed, api_usd=0, requested=64, failed=64-len(records), summary=summarize(records),
                as_of_correct=sum(r["as_of_correct"] for r in records),
                groups={k:summarize([r for r in records if r["scenario"]==k]) for k in sorted({r["scenario"] for r in records})},
                records=records)


if __name__=="__main__":
    print(json.dumps(benchmark(),indent=2,allow_nan=False))
