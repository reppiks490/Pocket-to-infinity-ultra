"""Actual source producer through the new roundtrip-qualified CSV gate."""
import hashlib,json,subprocess,sys
from pathlib import Path
from datetime import date,timedelta
root=Path(sys.argv[1]).resolve()
pins={"coverage.py":"d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d","roundtrip_csv.py":"cbad26bf0afb3bb79f74c80837a465c630eabff7e81bc59e7022e53434aabb5b","compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
def sha(x):return hashlib.sha256(x).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,raw,ok=True):
    p=subprocess.run([sys.executable,str(root/n)],input=raw,capture_output=True)
    assert p.returncode==(0 if ok else 2),(n,p.stderr)
    return p
d=date(2024,1,1)
def day(i):return (d+timedelta(days=i)).isoformat()
results=[]
for k in (109,110,111):
    ids=[f"id{i:02d}"+"🙂"*k for i in range(24)]
    raw=json.dumps({"start":day(0),"end":day(48),"spans":[{"id":x,"start":day(i),"end":day(i+24)} for i,x in enumerate(ids)]},ensure_ascii=False).encode()
    p=run("coverage.py",raw);r=json.loads(p.stdout)
    assert r["input_sha256"]==sha(raw)
    assert r["days"]==48 and r["covered_days"]==47 and r["overlap_days"]==45
    assert {x for s in r["segments"] for x in s["ids"]}==set(ids)
    g=run("roundtrip_csv.py",p.stdout,k==109)
    info={"emoji_per_id":k,"label_codepoints":k+4,"label_utf8_bytes":4*k+4,"input_sha256":sha(raw),"original_sha256":sha(p.stdout),"original_bytes":len(p.stdout),"gate_returncode":g.returncode,"gate_output_bytes":len(g.stdout)}
    if k<=110:
        c=run("compact_coverage.py",p.stdout);e=run("coverage_csv.py",c.stdout);info.update(compact_bytes=len(c.stdout),raw_export_bytes=len(e.stdout))
        if k==109:
            assert g.stdout==e.stdout
            restored=run("coverage_import.py",g.stdout);assert restored.stdout==p.stdout
            info.update(restored_sha256=sha(restored.stdout),csv_sha256=sha(g.stdout))
        else:
            assert not g.stdout and b"CSV exceeds" in g.stderr
            assert not run("coverage_import.py",e.stdout,False).stdout
            info["reason"]=g.stderr.decode().strip()
    else:
        assert not g.stdout and b"compact output exceeds" in g.stderr
        info["reason"]=g.stderr.decode().strip()
    results.append(info)
print(json.dumps({"schema":"saffron-v3-actual-unicode-roundtrip-gate-v1","source_refs":{"coverage.py":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9","gate_and_siblings":"169f3338f1ac5a9965ef81076cc6bb799591fd3a"},"pins":pins,"cases":results,"grade":"actual isolated direct source CLI composition","limitations":"Literal source code points and UTF-8 bytes, not grapheme counts; no native Pocket invocation or deployment."},indent=2,sort_keys=True))
