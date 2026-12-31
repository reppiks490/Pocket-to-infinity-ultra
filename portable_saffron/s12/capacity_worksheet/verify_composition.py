"""Fixed composition check: actual v12 source producer, S08 roundtrip CSV, new worksheet."""
from pathlib import Path
from datetime import date,timedelta
from fractions import Fraction
import hashlib,json,subprocess,sys
root=Path(sys.argv[1]);wrapper=Path(sys.argv[2]);tool=Path(sys.argv[3])
def sha(b):return hashlib.sha256(b).hexdigest()
checks=[(root/"saffron_date_coverage.py","d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d"),(wrapper/"roundtrip_csv.py","cbad26bf0afb3bb79f74c80837a465c630eabff7e81bc59e7022e53434aabb5b"),(wrapper/"coverage_import.py","b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"),(tool/"capacity_worksheet.py","3a8e4e21e283881f1ebef3f791f4b21019430b308847dab5b43fd706956e7bbb")]
for f,h in checks:assert sha(f.read_bytes())==h
def run(f,b):
    p=subprocess.run([sys.executable,"-B",str(f)],input=b,capture_output=True);assert p.returncode==0,p.stderr;return p.stdout
day=lambda i:(date(2024,1,1)+timedelta(days=i)).isoformat()
ranges=[(f"job-{i:02d}-é🙂",i,i+64) for i in range(64)]
raw=json.dumps({"start":day(0),"end":day(130),"spans":[{"id":n,"start":day(a),"end":day(b)} for n,a,b in ranges]},sort_keys=True).encode()
receipt=run(root/"saffron_date_coverage.py",raw)
csv=run(wrapper/"roundtrip_csv.py",receipt)
restored=run(wrapper/"coverage_import.py",csv);assert restored==receipt
report=run(tool/"capacity_worksheet.py",restored);d=json.loads(report)
active=[sum(a<=i<b for _,a,b in ranges) for i in range(130)]
assert d["assignment_days"]==sum(active)==4096
assert d["covered_days"]==sum(v>0 for v in active)==127
assert d["overlap_days"]==sum(v>1 for v in active)==125
assert d["peak_active"]==max(active)==64
assert d["average_active_all"]==str(Fraction(4096,130)) and d["average_active_covered"]==str(Fraction(4096,127))
assert d["per_id_days"]==[{"id":n,"days":64} for n,_,_ in ranges]
assert d["assignment_days"]!=d["covered_days"]
assert d["source_input_sha256_label"]==sha(raw)
print(json.dumps({"grade":"actual isolated fixed local source pipeline, not installed host or deployment","checks":{"span_count":64,"horizon":130,"assignment_days":4096,"covered_days":127,"overlap_days":125,"peak_active":64,"average_all":d["average_active_all"],"average_covered":d["average_active_covered"],"exact_restoration":True},"sha256":{"input":sha(raw),"receipt":sha(receipt),"csv":sha(csv),"restored":sha(restored),"worksheet":sha(report)},"python":sys.version.split()[0]},sort_keys=True,indent=2))
