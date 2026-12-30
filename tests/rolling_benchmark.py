"""Separate follow-up experiment. The first report motivated the algorithm, not an unseen test."""
from pathlib import Path
import json, random, statistics, sys, time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from research_benchmark import episode
from ultra.runtime import Runtime
from ultra.common import require

def compare():
    seed = 94118
    rng, rt = random.Random(seed), Runtime()
    settings = dict(window=8,penalty=.5,delay=2)
    records = []
    for scenario in ("stable","switch","exchangeable","rotating"):
        for index in range(32):
            data = episode(rng,scenario)
            actual, panel = data["first"], data["predictions"]
            baseline = list(map(statistics.fmean,zip(*panel)))
            row = dict(group=scenario,index=index)
            for key, route, extras in [
                ("fixed",None,{}),
                ("cumulative","research.delayed_pool",dict(rate=.05,delay=settings["delay"])),
                ("rolling","research.window_stack",dict(baseline=baseline,**settings))]:
                start = time.perf_counter()
                if route:
                    result = rt.call(route,dict(actual=actual,predictions=panel,**extras),"execute")
                    require(result["status"]=="EXECUTED")
                    series = result["result"]["pooled"]
                    row[key+"_digest"]=result["result_sha256"]
                else:
                    series = list(map(statistics.fmean,zip(*panel)))
                row[key] = statistics.fmean(abs(a-b) for a,b in zip(series,data["final"]))
                row[key+"_ms"] = 1000*(time.perf_counter()-start)
            records.append(row)
    def summary(rows):
        return dict(n=len(rows), rolling_beats_fixed=sum(r["rolling"]<r["fixed"] for r in rows),
                    mae={k:statistics.fmean(r[k] for r in rows) for k in ("fixed","cumulative","rolling")},
                    median_ms={k:statistics.median(r[k+"_ms"] for r in rows) for k in ("fixed","cumulative","rolling")})
    return dict(seed=seed, api_usd=0, settings=settings, requested=128, failed=128-len(records),
                all=summary(records), groups={g:summary([r for r in records if r["group"]==g])
                    for g in sorted({r["group"] for r in records})}, records=records)

if __name__=="__main__":
    print(json.dumps(compare(),indent=2))
