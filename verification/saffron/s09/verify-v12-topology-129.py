"""Direct v12 source-only qualification of the exact 129-segment topology."""
import datetime as dt, hashlib, json, pathlib, subprocess, sys
ROOT=pathlib.Path(sys.argv[1])
PINS={"saffron_date_coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d","saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a"}
def digest(b):return hashlib.sha256(b).hexdigest()
for name,sha in PINS.items():assert digest((ROOT/name).read_bytes())==sha
def run(name,raw):return subprocess.run([sys.executable,str(ROOT/name)],input=raw,capture_output=True,check=False)
def enc(x):return json.dumps(x,ensure_ascii=True,sort_keys=True).encode()
start=dt.date(2024,1,1)
def day(i):return (start+dt.timedelta(days=i)).isoformat()
# 64 nonoverlapping one-day spans with 65 gaps, full 3660-day horizon.
spans=[{"id":f"item-{i:02d}-é🙂","start":day(2*i+1),"end":day(2*i+2)} for i in range(64)]
a={"start":day(0),"end":day(3660),"spans":spans}
raw=enc(a);p=run("saffron_date_coverage.py",raw);assert p.returncode==0,p.stderr
d=json.loads(p.stdout)
expected=[{"start":day(i),"end":day(i+1 if i<128 else 3660),"days":1 if i<128 else 3532,"ids":[spans[i//2]["id"]] if i%2 else []} for i in range(129)]
assert d["segments"]==expected
assert [d[k] for k in ("days","covered_days","overlap_days","uncovered_days")]==[3660,64,0,3596]
assert d["input_sha256"]==digest(raw)
q=run("saffron_compact_coverage.py",p.stdout);assert q.returncode==0,q.stderr
assert json.loads(q.stdout)==d and len(q.stdout)<=262144
rev=dict(a,spans=list(reversed(spans)));rr=run("saffron_date_coverage.py",enc(rev));assert rr.returncode==0
rd=json.loads(rr.stdout);assert rd["segments"]==expected and rd["input_sha256"]!=d["input_sha256"]
rq=run("saffron_compact_coverage.py",rr.stdout);assert rq.returncode==0 and json.loads(rq.stdout)==rd
# Counterfactual: split the final empty gap, preserving duration/summary, gives 130 segments.
bad=json.loads(p.stdout);bad["segments"][-1].update(end=day(129),days=1);bad["segments"].append({"start":day(129),"end":day(3660),"days":3531,"ids":[]})
b=run("saffron_compact_coverage.py",enc(bad));assert (b.returncode,b.stdout)==(2,b"") and b"bad segments" in b.stderr
# A producer cannot emit more than 64 spans.
too=dict(a,spans=spans+[{"id":"extra","start":day(129),"end":day(130)}]);t=run("saffron_date_coverage.py",enc(too));assert t.returncode==2 and "at most 64" in t.stdout.decode()
# Wrong expectation that the unoccupied tail is one day must be rejected by the oracle.
assert expected[-1]["days"]!=1
print(json.dumps({"source_pins":PINS,"base":"a353303aa621969524b840c0998b0d26e821f20d","python":sys.version.split()[0],"checks":{"segments":len(expected),"days":3660,"covered":64,"overlap":0,"uncovered":3596,"producer_to_compact_exact":True,"permutation_equal_segments_distinct_input_hash":True,"130_segment_refusal":b.stderr.decode().strip(),"65_span_refusal":json.loads(t.stdout),"wrong_tail_counterexample":True},"sha256":{"input":digest(raw),"pretty":digest(p.stdout),"compact":digest(q.stdout),"permuted_compact":digest(rq.stdout)},"bytes":{"input":len(raw),"pretty":len(p.stdout),"compact":len(q.stdout)},"grade":"actual isolated direct source CLI; not installed or deployed host"},sort_keys=True,indent=2))
