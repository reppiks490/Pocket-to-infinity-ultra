"""Fixed Unicode serialization budget comparison; no cap changes or data loss."""
import hashlib,json,subprocess,sys
from datetime import date,timedelta
from pathlib import Path
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
pins={"coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d",
      "coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60",
      "coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
for f,h in pins.items():assert sha((here/f).read_bytes())==h
def call(f,b):return subprocess.run([sys.executable,str(here/f)],input=b,capture_output=True)
def good(f,b):
    r=call(f,b);assert r.returncode==0,r.stderr;return r.stdout
def fixture(n):
    start=date(1996,1,1)
    a={"start":start.isoformat(),"end":(start+timedelta(days=2*n)).isoformat(),
       "spans":[{"id":f"id{i:02d}"+"🙂"*124,"start":(start+timedelta(days=i)).isoformat(),
                 "end":(start+timedelta(days=i+n)).isoformat()} for i in range(n)]}
    return json.dumps(a,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def compact(raw):
    # Only the already-reviewed schema output: strings, exact integers, lists/objects.
    x=json.loads(raw)
    assert x["schema"]=="saffron-date-coverage-v1"
    b=json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    assert json.loads(b)==x
    assert x["input_sha256"]==json.loads(b)["input_sha256"]
    return b
def refused(b):
    r=call("coverage_csv.py",b);assert r.returncode==2 and r.stdout==b"" and b"input exceeds 262144 bytes" in r.stderr
raw=fixture(16);pretty=good("coverage.py",raw);small=compact(pretty)
assert len(pretty)>262144 and len(small)<262144
refused(pretty)
csv=good("coverage_csv.py",small);restored=good("coverage_import.py",csv)
assert restored==pretty
large_raw=fixture(24);large=good("coverage.py",large_raw);large_compact=compact(large)
assert len(large_compact)>262144
refused(large_compact)
print(json.dumps({"grade":"actual isolated fixed CLI roundtrip; unchanged documented caps","source_hashes":pins,
 "fit_case":{"source_bytes":len(raw),"source_sha256":sha(raw),"pretty_bytes":len(pretty),"pretty_sha256":sha(pretty),
 "compact_utf8_bytes":len(small),"compact_utf8_sha256":sha(small),"semantic_equality":True,
 "csv_bytes":len(csv),"csv_sha256":sha(csv),"original_pretty_bytes_restored":True},
 "refused_case":{"source_bytes":len(large_raw),"source_sha256":sha(large_raw),"pretty_bytes":len(large),
 "compact_utf8_bytes":len(large_compact),"compact_utf8_sha256":sha(large_compact),"output_refused":True}},indent=2,sort_keys=True))
