"""Fixed synthetic 1000-descriptor benchmark; no native registry, network or execution."""
import hashlib,json,statistics,time,tracemalloc
from test_intent_index import workload,candidate,prior

def ms(fn):
    start=time.perf_counter_ns()
    value=fn()
    return (time.perf_counter_ns()-start)/1e6,value

def percentile(values,p):
    values=sorted(values)
    return values[min(len(values)-1,int((len(values)-1)*p))]

def main():
    rows,queries=workload()
    raw=json.dumps([rows,queries],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    prep,index=ms(lambda:candidate.prepare(rows))
    tracemalloc.start()
    candidate.prepare(rows)
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    timings=[[],[]]
    checksum=None
    for round_ in range(3):
        for lane in ([0,1] if round_%2 else [1,0]):
            output=[]
            for q in queries:
                fn=(lambda:prior.rank(q,rows,k=10)) if lane==0 else (lambda:index.rank(q,k=10))
                duration,res=ms(fn)
                timings[lane].append(duration)
                assert res["invocation_authorized"] is False
                output.append(res)
            receipt=hashlib.sha256(json.dumps(output,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if checksum is None:checksum=receipt
            assert checksum==receipt, "result mismatch"
    print(json.dumps({"descriptors":len(rows),"queries":len(queries),"rounds":3,
        "fixture_sha256":hashlib.sha256(raw).hexdigest(),"snapshot_sha256":index.snapshot_sha256,
        "result_sha256":checksum,"prepare_ms":round(prep,3),"prepare_peak_traced_bytes":peak,
        "baseline_median_ms":round(statistics.median(timings[0]),4),"baseline_p95_ms":round(percentile(timings[0],.95),4),
        "indexed_median_ms":round(statistics.median(timings[1]),4),"indexed_p95_ms":round(percentile(timings[1],.95),4),
        "posting_memberships":sum(map(len,index._postings.values()))},sort_keys=True))
if __name__=="__main__":main()
