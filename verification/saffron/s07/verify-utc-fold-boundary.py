"""S07 strict UTC-window boundary; synthetic explicit offsets, no IANA claim."""
import hashlib,json,platform
from pathlib import Path
from reconcile import audit
PIN="d96e8ebdf084be8aaf87b2188ba7153c61dd2775"
def row(src,a,b,rev="r"):
    return dict(measurement_id="synthetic",window_start=a,window_end=b,unit="count",source_id=src,revision_id=rev,value="1")
# Same clock labels, two explicit offsets; independent manual subtraction.
folds=[["2026-11-01T01:00:00-05:00","2026-11-01T01:30:00-05:00","2026-11-01T06:00:00Z","2026-11-01T06:30:00Z"],["2026-11-01T01:00:00-06:00","2026-11-01T01:30:00-06:00","2026-11-01T07:00:00Z","2026-11-01T07:30:00Z"]]
cases=[]
def compare(name,x,expected):
    try:
        r=audit(x)
        actual=[[g["window_start"],g["window_end"],g["source_count"],g["comparable"]] for g in r["groups"]]
    except ValueError as e:actual=str(e)
    assert actual==expected,(name,actual,expected)
    cases.append(dict(id=name,input=x,expected=expected,actual=actual,status="refused_as_expected" if isinstance(expected,str) else "pass"))
rows=[row(s,a,b,str(i)) for i,(_,_,a,b) in enumerate(folds) for s in ("A","B")]
expected=[[a,b,2,True] for _,_,a,b in folds]
compare("two-UTC-fold-windows",dict(tolerance="0",claims=rows),expected)
compare("reverse-fold-windows",dict(tolerance="0",claims=rows[::-1]),expected)
# Raw offsets require prior explicit normalization even if equivalent.
for i,(a,b,_,_) in enumerate(folds):
    compare("raw-offset-"+str(i),dict(tolerance="0",claims=[row("A",a,b)]),"invalid_timestamp")
for name,a,b in [
("no-offset","2026-11-01T01:00:00","2026-11-01T01:30:00"),
("explicit-plus-zero","2026-11-01T06:00:00+00:00","2026-11-01T06:30:00Z"),
("fractional-seconds","2026-11-01T06:00:00.000Z","2026-11-01T06:30:00Z"),
("unknown-offset","2026-11-01T06:00:00-00:00","2026-11-01T06:30:00Z"),
]:
    compare(name,dict(tolerance="0",claims=[row("A",a,b)]),"invalid_timestamp")
# Negative control: falsely map both folds to first offset; compare number of windows.
collapsed=[row(s,folds[0][2],folds[0][3],str(i)) for i in range(2) for s in ("A","B")]
wrong=audit(dict(tolerance="0",claims=collapsed))["counts"]["groups"]
assert wrong==1 and len(expected)==2
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/native_data/reconcile.py",source_sha256=hashlib.sha256(Path("reconcile.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",explicit_offset_vectors=folds,cases=cases,negative_control=dict(wrong_group_count=wrong,expected_group_count=2,detected=True),limitations="Explicit synthetic offsets; no local IANA rule claim. Exact Z profile only, upstream normalization required. No native invocation/deployment."),sort_keys=True,indent=2))
