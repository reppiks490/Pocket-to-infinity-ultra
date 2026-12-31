"""Fixed explicit-offset temporal boundary checks on S07 direct CLI."""
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).with_name("offset_overlap.py")
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="2926d420930fd9ed6955da26a06f6088217645243c4d580e57287292c076a381"
def obj(a,b):return {"a":{"start":a[0],"end":a[1]},"b":{"start":b[0],"end":b[1]}}
normal=("2024-01-01T00:00:00Z","2024-01-01T00:00:01Z")
cases=[
("opposite_14h",("2024-01-01T14:00:00+14:00","2024-01-01T14:00:01+14:00"),("2023-12-31T10:00:00-14:00","2023-12-31T10:00:01-14:00"),"2024-01-01T00:00:00Z","2024-01-01T00:00:01Z"),
("lower_boundary",("0001-01-01T14:00:00+14:00","0001-01-01T14:00:01+14:00"),("0001-01-01T00:00:00Z","0001-01-01T00:00:01Z"),"0001-01-01T00:00:00Z","0001-01-01T00:00:01Z"),
("upper_boundary",("9999-12-31T09:59:58-14:00","9999-12-31T09:59:59-14:00"),("9999-12-31T23:59:58Z","9999-12-31T23:59:59Z"),"9999-12-31T23:59:58Z","9999-12-31T23:59:59Z"),
("century_leap",("2000-03-01T00:00:00+12:00","2000-03-01T00:00:01+12:00"),("2000-02-29T12:00:00Z","2000-02-29T12:00:01Z"),"2000-02-29T12:00:00Z","2000-02-29T12:00:01Z")]
def call(a,b):
    raw=json.dumps(obj(a,b),separators=(",",":"),sort_keys=True).encode()
    q=subprocess.run([sys.executable,str(p)],input=raw,capture_output=True);return sha(raw),q.returncode,json.loads(q.stdout)
results=[]
for name,a,b,s,e in cases:
    digest,code,x=call(a,b);assert code==0
    assert x["intersection"]=={"start":s,"end":e} and type(x["intersection_seconds"]) is int and x["intersection_seconds"]==1
    results.append({"case":name,"input_sha256":digest,"intersection":x["intersection"],"seconds":1})
bad=[("lower_utc_overflow",("0001-01-01T00:00:00+14:00","0001-01-01T15:00:00+14:00")),
("upper_utc_overflow",("9999-12-31T09:59:59-14:00","9999-12-31T10:00:00-14:00")),
("invalid_minute",("2024-01-01T00:00:00+00:60",normal[1])),
("leap_second",("2024-01-01T00:00:60Z",normal[1])),
("fractional_second",("2024-01-01T00:00:00.5Z",normal[1])),
("nonleap_century",("1900-02-29T00:00:00Z","1900-03-01T00:00:00Z"))]
refusals=[]
for name,a in bad:
    digest,code,x=call(a,normal);assert code==2 and "error" in x
    refusals.append({"case":name,"input_sha256":digest,"refused":True})
assert all(r["seconds"]==1 for r in results) # wrong inclusive endpoint count would give 2
print(json.dumps({"grade":"actual isolated explicit-offset CLI, no IANA rules or native system",
 "source_sha256":sha(p.read_bytes()),"positive":results,"refusals":refusals,
 "wrong_inclusive_seconds_count_rejected":True},indent=2,sort_keys=True))
