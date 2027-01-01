"""Run with routing_baseline.py copied from exact original source. No provider dispatch."""
import importlib,json,statistics,time
from pocket_executor import Executor,digest
from routing import recommendation,_route_terms
from routing_baseline import recommendation as baseline
from test_routing_v3 import MATRIX as M3
from test_routing_v4 import MATRIX as M4
from test_routing_v5 import MATRIX as M5
from test_routing_v6 import MATRIX as M6,workflow
from pathlib import Path
def blocked(*args):raise AssertionError("unexpected network")
e=Executor(blocked)
cases=[(x[0],x[1]) for m in (M3,M4,M5,M6) for x in m]+[('Local workflow',workflow(q)) for q in (2,.5)]+[('unknown query '+str(i),{}) for i in range(8)]
def run(fn):
 return [fn(e,q,a) for q,a in cases]
refs=run(baseline);_route_terms.cache_clear();first=run(recommendation);assert refs==first
before=[];after=[]
for i in range(5):
 for f,l in ((baseline,before),(recommendation,after)) if i%2==0 else ((recommendation,after),(baseline,before)):
  t=time.perf_counter();v=run(f);l.append((time.perf_counter()-t)*1000);assert v==refs
out={'cases':len(cases),'routes':len(e.routes),'baseline_ms':before,'optimized_ms':after,'baseline_median_ms':statistics.median(before),'optimized_median_ms':statistics.median(after),'speedup':statistics.median(before)/statistics.median(after),'exact_results_sha256':digest(refs),'cache':_route_terms.cache_info()._asdict(),'network_dispatches':0}
print(json.dumps(out,indent=2));Path('../p18g-benchmark.json').write_text(json.dumps(out,indent=2))
