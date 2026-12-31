"""Independent exact boundary replay of fixed direct CSV adapter."""
import csv,datetime as dt,hashlib,io,json,pathlib,subprocess,sys
candidate,original=map(pathlib.Path,sys.argv[1:3])
pins={"direct_adapters.py":"5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743","saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","saffron_coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","saffron_coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"}
refs={"roundtrip_csv.py":"cbad26bf0afb3bb79f74c80837a465c630eabff7e81bc59e7022e53434aabb5b","compact_coverage.py":pins["saffron_compact_coverage.py"],"coverage_csv.py":pins["saffron_coverage_csv.py"],"coverage_import.py":pins["saffron_coverage_import.py"]}
def digest(b):return hashlib.sha256(b).hexdigest()
for path,ps in ((candidate,pins),(original,refs)):
    for n,h in ps.items():assert digest((path/n).read_bytes())==h
sys.path.insert(0,str(candidate.resolve()))
from direct_adapters import coverage_roundtrip_csv
start=dt.date(2024,1,1)
def day(i):return (start+dt.timedelta(days=i)).isoformat()
def label(i):return (f'{i:02d}, "é"\r\n🙂漢e\u0301'+"q"*128)[:128]
ids=[label(i) for i in range(64)]
segments=[{"start":day(i),"end":day(i+1 if i<128 else 3660),"days":1 if i<128 else 3532,"ids":[ids[i//2]] if i%2 else []} for i in range(129)]
d={"schema":"saffron-date-coverage-v1","convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption","input_sha256":digest(b"synthetic independently constructed max-row receipt"),"days":3660,"covered_days":64,"overlap_days":0,"uncovered_days":3596,"segments":segments}
raw=json.dumps(d,ensure_ascii=True,sort_keys=True).encode()
def fixed(b):return subprocess.run([sys.executable,"-B",str(original/"roundtrip_csv.py")],input=b,capture_output=True,timeout=20)
results=[]
for name,b in [("max_rows_labels",raw),("max_input_bytes",raw+b" "*(1048576-len(raw)))]:
    actual=coverage_roundtrip_csv(b);control=fixed(b)
    assert control.returncode==0 and control.stdout==actual,control.stderr
    rows=list(csv.reader(io.StringIO(actual.decode(),newline=""),strict=True))
    assert rows[0]==["start","end","days","active_ids_json","source_input_sha256"] and len(rows)==130
    for r,s in zip(rows[1:],segments):
        assert r[:3]==[s["start"],s["end"],str(s["days"])] and json.loads(r[3])==s["ids"] and r[4]==d["input_sha256"]
    results.append({"case":name,"input_bytes":len(b),"input_sha256":digest(b),"output_bytes":len(actual),"output_sha256":digest(actual),"rows":129,"labels":64,"label_codepoints":128,"exact_reference_and_independent_rows":True})
bad=dict(d,covered_days=63)
for name,b in [("over_input_cap",raw+b" "*(1048577-len(raw))),("wrong_covered_total",json.dumps(bad).encode())]:
    control=fixed(b);assert control.returncode==2 and control.stdout==b"",control.stderr
    try:coverage_roundtrip_csv(b)
    except ValueError as exc:results.append({"case":name,"input_bytes":len(b),"input_sha256":digest(b),"matched_refusal":str(exc)})
    else:raise AssertionError("unexpected acceptance")
print(json.dumps({"grade":"actual isolated direct fixed source; not gateway transport, installed host or deployment","candidate_head":"3baa01d0941bce88925e9f6248af7e661cd194eb","original_head":"169f3338f1ac5a9965ef81076cc6bb799591fd3a","pins":pins,"reference_pins":refs,"python":sys.version.split()[0],"results":results,"gateway_limit":"candidate notes propose 524288-byte inner envelope; 1MiB acceptance here is direct source only"},sort_keys=True,indent=2))
