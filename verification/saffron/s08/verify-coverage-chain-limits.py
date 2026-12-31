"""Fixed composed coverage/CSV maximum envelope and explicit size refusal."""
from pathlib import Path
from datetime import date,timedelta
import hashlib,json,subprocess,sys
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
pins={"coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d",
      "coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60",
      "coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
for f,h in pins.items():assert sha((here/f).read_bytes())==h
def enc(a):return json.dumps(a,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()
def call(file,b):return subprocess.run([sys.executable,str(here/file)],input=b,capture_output=True)
def ok(file,b):
    r=call(file,b);assert r.returncode==0,r.stderr;return r.stdout
def fixed(start,days,spans):return {"start":start.isoformat(),"end":(start+timedelta(days=days)).isoformat(),"spans":spans}
start=date(1996,1,1)
spans=[{"id":f"id{i:02d}","start":(start+timedelta(days=i*59-25)).isoformat(),"end":(start+timedelta(days=i*59-25+38+(i%5)*17)).isoformat()} for i in range(64)]
raw=enc(fixed(start,3660,spans))
receipt=ok("coverage.py",raw);parsed=json.loads(receipt);assert len(parsed["segments"])==125
csv=ok("coverage_csv.py",receipt);reconstructed=ok("coverage_import.py",csv);assert reconstructed==receipt
# Unicode-heavy but source-valid bounded fixture, rejected by downstream cap.
spans=[{"id":f"id{i:02d}"+"🙂"*124,"start":(start+timedelta(days=i)).isoformat(),
        "end":(start+timedelta(days=i+24)).isoformat()} for i in range(24)]
heavy=enc(fixed(start,48,spans));assert len(heavy)<65536
expanded=ok("coverage.py",heavy)
assert len(expanded)>262144
fail=call("coverage_csv.py",expanded)
assert fail.returncode==2 and fail.stdout==b"" and b"input exceeds 262144 bytes" in fail.stderr
print(json.dumps({"grade":"actual isolated exact fixed S06→S08→S09 CLIs, no native host",
 "source_hashes":pins,"max_short_id_fixture":{"input_sha256":sha(raw),"segments":125,"receipt_bytes":len(receipt),
 "receipt_sha256":sha(receipt),"csv_bytes":len(csv),"csv_sha256":sha(csv),"reconstructed_exact":True},
 "source_valid_heavy_fixture":{"input_bytes":len(heavy),"input_sha256":sha(heavy),"source_receipt_bytes":len(expanded),
 "source_receipt_sha256":sha(expanded),"csv_refusal":"input exceeds 262144 bytes","csv_stdout_bytes":len(fail.stdout),
 "downstream_import_not_run":True}},indent=2,sort_keys=True))
