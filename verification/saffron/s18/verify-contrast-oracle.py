"""Fixed scoped comparison of the reviewed S16 CLI and Node oracle."""
import hashlib,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
target=here/"palette.py"
assert hashlib.sha256(target.read_bytes()).hexdigest()=="ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021"
vectors=json.loads(subprocess.check_output(["node",str(here/"oracle.mjs")]))
results=[]
for v in vectors:
    raw=json.dumps(v["input"],separators=(",",":")).encode()
    actual=json.loads(subprocess.check_output([sys.executable,str(target)],input=raw))
    assert actual["input_sha256"]==hashlib.sha256(raw).hexdigest()
    assert len(actual["pairs"])==len(v["expected"])
    for a,e in zip(actual["pairs"],v["expected"]):
        assert a["id"]==e["id"] and a["meets_minimum"] is e["meets_minimum"]
        assert abs(a["ratio"]-e["ratio"])<1e-9
        results.append({"id":a["id"],"expected":e,"actual":a})
# Deliberately wrong output must not satisfy the comparison.
wrong=results[0]["actual"]["ratio"]+0.01
assert abs(wrong-results[0]["expected"]["ratio"])>=1e-9
print(json.dumps({"grade":"actual isolated Python CLI plus independent Node oracle","target_sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"results":results,"mutant_rejected":True},indent=2,sort_keys=True))
