"""Seed-fixed synthetic held-out partial-token benchmark, advisory only."""
import hashlib,json,random,statistics,time
from test_intent_prefix import prefix

def main():
    rng=random.Random(427)
    rows=[{"id":i,"name":f"fixture.code{i:04d}item","aliases":[],"description":"synthetic","state":"declared"} for i in range(1000)]
    query_ids=rng.sample(range(1000),100)
    queries=[(f"code{i:04d}",i) for i in query_ids]
    start=time.perf_counter_ns();index=prefix.prepare_prefix(rows);prep=(time.perf_counter_ns()-start)/1e6
    times=[[],[]];counts=[0,0]
    for n in range(5):
        for lane in ([0,1] if n%2 else [1,0]):
            hits=0
            for query,idx in queries:
                start=time.perf_counter_ns()
                r=(index._index.rank(query,k=3) if lane==0 else index.rank(query,k=3))
                times[lane].append((time.perf_counter_ns()-start)/1e6)
                ids={x["id"] for x in r["candidates"]}
                if lane==0:assert not ids
                else:assert ids=={idx} and r["suggested_id"] is None
                assert not r["invocation_authorized"]
                hits+=idx in ids
            counts[lane]+=hits
    assert index.rank("code")["status"]=="PREFIX_TOO_BROAD"
    fixture=hashlib.sha256(json.dumps([rows,queries],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    def p95(t):return sorted(t)[int((len(t)-1)*.95)]
    print(json.dumps({"fixture_sha256":fixture,"descriptors":1000,"queries_per_round":100,"rounds":5,
        "baseline_relevant_hits":counts[0],"prefix_relevant_hits":counts[1],
        "baseline_median_ms":round(statistics.median(times[0]),4),"baseline_p95_ms":round(p95(times[0]),4),
        "prefix_median_ms":round(statistics.median(times[1]),4),"prefix_p95_ms":round(p95(times[1]),4),
        "prepare_ms":round(prep,3),"broad_prefix_refused":True,"authorization":False},sort_keys=True))
if __name__=="__main__":main()
