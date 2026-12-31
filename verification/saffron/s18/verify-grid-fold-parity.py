"""S18 paired runtime replay of the exact S07 grid fold fixture."""
import hashlib,json,platform,subprocess
from pathlib import Path
from grid_coverage import coverage,InputError
pins=[("grid.mjs","f1d2ecd402756de938c3914cee85b8e93fc385f4","portable_lattice/l03/js-coverage/grid.mjs"),("grid_coverage.py","61f4d7647e95531742b02afe20cd54f161b6f595","portable_pepe/native_data/grid_coverage.py"),("prior.json","16781f773a26c2ed6c518f8124fc8920e26a12bc","evidence/saffron/s07/grid-fold-result.json")]
def sha(b):return hashlib.sha256(b).hexdigest()
prior=json.loads(Path("prior.json").read_bytes())
cases=[]
for c in prior["cases"]:
    raw=json.dumps(c["input"],sort_keys=True,separators=(",",":")).encode()
    try:py=coverage(**c["input"])
    except InputError as e:py=str(e)
    run=subprocess.run(["node","grid-fold-driver.mjs"],input=raw,capture_output=True,timeout=10)
    assert run.returncode==0 and not run.stderr
    js=json.loads(run.stdout)
    if isinstance(c["expected"],str):
        assert py==c["expected"] and js=={"status":"invalid_input"}
        actual=py;status="refused_as_expected"
    else:
        assert js["status"]=="ok" and js["receipt"]==py
        actual={k:py[k] for k in c["expected"]}
        assert js["union"]["union"]==py["observed_buckets"] and js["union"]["expected"]==py["expected_buckets"]
        assert actual==c["expected"]
        status="pass"
    cases.append(dict(id=c["id"],input=c["input"],input_sha256=sha(raw),expected=c["expected"],actual=actual,python=py,node=js,status=status,reused=True))
# Wrong normalization merges two explicit-offset points into one occupied timestamp.
assert cases[0]["actual"]["observed_buckets"]==2 and prior["negative_control"]["wrong_actual"]["observed_buckets"]==1
print(json.dumps(dict(grade="actual isolated",runtime=dict(python=platform.python_version(),node=subprocess.check_output(["node","--version"],text=True).strip()),sources=[dict(path=path,ref=ref,sha256=sha(Path(local).read_bytes())) for local,ref,path in pins],cases=cases,negative_control=dict(wrong_observed=1,expected_observed=2,detected=True),new_unique_cases=0,limitations="Single-source receipt equality and union cardinality; refusal classes align but error text differs. Reused S07 input vectors. No browser, external data, native invocation or deployment."),sort_keys=True,indent=2))
