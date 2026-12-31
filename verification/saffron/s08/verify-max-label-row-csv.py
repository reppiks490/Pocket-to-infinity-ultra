"""Exact S08 maximum-row/maximum-label typed CSV replay, synthetic only."""
import csv,datetime as dt,hashlib,io,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1])
pins={"saffron_date_coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d","roundtrip_csv.py":"cbad26bf0afb3bb79f74c80837a465c630eabff7e81bc59e7022e53434aabb5b","compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
def digest(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert digest((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True)
start=dt.date(2024,1,1)
def day(i):return (start+dt.timedelta(days=i)).isoformat()
def label(i):return (f'item-{i:02d}, "é"\r\n🙂漢e\u0301'+"x"*128)[:128]
spans=[{"id":label(i),"start":day(2*i+1),"end":day(2*i+2)} for i in range(64)]
assert all(len(s["id"])==128 for s in spans)
raw=json.dumps({"start":day(0),"end":day(3660),"spans":spans},ensure_ascii=True,sort_keys=True).encode()
p=run("saffron_date_coverage.py",raw);assert p.returncode==0,p.stderr
d=json.loads(p.stdout);assert (d["days"],d["covered_days"],d["overlap_days"],d["uncovered_days"])==(3660,64,0,3596)
q=run("roundtrip_csv.py",p.stdout);assert q.returncode==0,q.stderr
rows=list(csv.reader(io.StringIO(q.stdout.decode("utf8"),newline=""),strict=True))
assert len(rows)==130
assert rows[0]==["start","end","days","active_ids_json","source_input_sha256"]
for i,row in enumerate(rows[1:]):
    assert row[:3]==[day(i),day(i+1 if i<128 else 3660),str(1 if i<128 else 3532)]
    assert json.loads(row[3])==([label(i//2)] if i%2 else [])
    assert row[4]==digest(raw)
restored=run("coverage_import.py",q.stdout);assert restored.returncode==0 and json.loads(restored.stdout)==d
# Inert CSV byte record has CRLF between rows; literal control characters live in the JSON string.
assert q.stdout.count(b"\r\n")==130
# A single changed row digest or header order must prevent typed restore.
def emit(rows):
    b=io.StringIO(newline="");csv.writer(b,lineterminator="\r\n").writerows(rows);return b.getvalue().encode()
bad=[r[:] for r in rows];bad[64][4]="0"*64
a=run("coverage_import.py",emit(bad));assert (a.returncode,a.stdout)==(2,b"") and b"mixed source digest" in a.stderr
bad=[r[:] for r in rows];bad[0][0],bad[0][1]=bad[0][1],bad[0][0]
b=run("coverage_import.py",emit(bad));assert (b.returncode,b.stdout)==(2,b"") and b"column order" in b.stderr
print(json.dumps({"grade":"actual isolated fixed local source CLI; no spreadsheet execution, installed host or deployment","python":sys.version.split()[0],"source_pins":pins,"producer_ref":"4621cbe6a8ea23f735aaae3d8e8162be40285c66","wrapper_ref":"169f3338f1ac5a9965ef81076cc6bb799591fd3a","checks":{"data_rows":129,"label_codepoints":128,"distinct_labels":64,"exact_csv_header_and_rows":True,"typed_roundtrip":True,"mixed_digest_refused":a.stderr.decode().strip(),"reordered_header_refused":b.stderr.decode().strip()},"bytes":{"input":len(raw),"pretty":len(p.stdout),"csv":len(q.stdout),"restored":len(restored.stdout)},"sha256":{"input":digest(raw),"pretty":digest(p.stdout),"csv":digest(q.stdout),"restored":digest(restored.stdout)}},sort_keys=True,indent=2))
