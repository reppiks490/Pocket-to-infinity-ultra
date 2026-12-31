"""S07 grid occupancy on explicit-offset fold windows, synthetic only."""
import hashlib,json,platform
from pathlib import Path
from grid_coverage import coverage,InputError
PIN="61f4d7647e95531742b02afe20cd54f161b6f595"
prior=json.loads(Path("prior.json").read_bytes())
folds=prior["explicit_offset_vectors"]
assert len(folds)==2
a,b=folds[0][2],folds[1][2]
finish=folds[1][3]
gap=[{"start":folds[0][3],"end":b,"buckets":1}]
def project(r):
    return {k:r[k] for k in ("expected_buckets","observed_buckets","missing_buckets","observed_fraction","duplicate_on_grid_observations","off_grid_observations","out_of_window_observations","gap_ranges")}
expected=dict(expected_buckets=3,observed_buckets=2,missing_buckets=1,observed_fraction=dict(numerator=2,denominator=3),duplicate_on_grid_observations=0,off_grid_observations=0,out_of_window_observations=0,gap_ranges=gap)
cases=[]
def check(name,obs,expect):
    spec=dict(start=a,end=finish,step_seconds=1800,observations=obs)
    try: actual=project(coverage(**spec))
    except InputError as e:actual=str(e)
    assert actual==expect,(name,actual,expect)
    cases.append(dict(id=name,input=spec,expected=expect,actual=actual,status="refused_as_expected" if isinstance(expect,str) else "pass",reused_fold_vectors=True))
check("two-offset-starts", [a,b], expected)
check("unordered-duplicate-offgrid-exclusive-end", [finish,b,a,a,"2026-11-01T06:15:00Z"], {**expected,"duplicate_on_grid_observations":1,"off_grid_observations":1,"out_of_window_observations":1})
check("raw-explicit-offset-refused", [folds[0][0]],"timestamp must be canonical YYYY-MM-DDTHH:MM:SSZ")
check("raw-naive-refused",["2026-11-01T01:00:00"],"timestamp must be canonical YYYY-MM-DDTHH:MM:SSZ")
wrong=project(coverage(a,finish,1800,[a,a]))
assert wrong["observed_buckets"]==1 and wrong["duplicate_on_grid_observations"]==1 and wrong!=expected
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/native_data/grid_coverage.py",source_sha256=hashlib.sha256(Path("grid_coverage.py").read_bytes()).hexdigest(),prior_ref="b33b8055802c39ba95ffe3b143d857e7edc942ce",prior_sha256=hashlib.sha256(Path("prior.json").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_observations=[a,a],wrong_actual=wrong,detected=True),limitations="Reused prior synthetic explicit-offset vectors in a new grid composition; no IANA rule, provider completeness, native invocation, or deployment."),sort_keys=True,indent=2))
