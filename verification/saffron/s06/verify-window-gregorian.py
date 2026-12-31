"""Gregorian window admissibility in source-claim reconciliation; no current clock."""
import hashlib,json,platform
from pathlib import Path
from reconcile import audit
PIN="d96e8ebdf084be8aaf87b2188ba7153c61dd2775"
def spec(a,b):
    return dict(tolerance="0",claims=[dict(measurement_id="synthetic",window_start=a,window_end=b,unit="count",source_id=s,revision_id="r",value="1") for s in ("A","B")])
vectors=[
("early-year","0001-01-01","0001-01-02",None),
("400-year-leap","1600-02-29","1600-03-01",None),
("nonleap-century","1700-02-29","1700-03-01","invalid_timestamp"),
("1900-nonleap","1900-02-29","1900-03-01","invalid_timestamp"),
("2000-leap","2000-02-29","2000-03-01",None),
("2100-nonleap","2100-02-29","2100-03-01","invalid_timestamp"),
("2400-leap","2400-02-29","2400-03-01",None),
("last-year","9999-12-30","9999-12-31",None),
("zero-year","0000-12-31","0001-01-01","invalid_timestamp"),
("month-end","2024-04-31","2024-05-01","invalid_timestamp"),
("equal","2024-02-29","2024-02-29","invalid_window"),
("reversed","2024-03-01","2024-02-29","invalid_window"),
]
cases=[]
for name,a,b,err in vectors:
    x=spec(a+"T00:00:00Z",b+"T00:00:00Z")
    exp=err or {"counts":{"input_claims":2,"unique_claims":2,"comparable_groups":1,"groups":1},"window":[x["claims"][0]["window_start"],x["claims"][0]["window_end"]],"disagreement":False}
    try:
        r=audit(x); g=r["groups"][0]
        actual={"counts":r["counts"],"window":[g["window_start"],g["window_end"]],"disagreement":g["tolerance_disagreement"]}
    except ValueError as e:actual=str(e)
    assert actual==exp,(name,actual,exp)
    cases.append(dict(id=name,input=x,expected=exp,actual=actual,status="refused_as_expected" if err else "pass"))
# Deliberate wrong expected leap rule (year divisible by four alone).
wrong=[c["id"] for c in cases if c["id"] in ("nonleap-century","1900-nonleap","2100-nonleap") and c["actual"]=="invalid_timestamp"]
assert len(wrong)==3
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/native_data/reconcile.py",source_sha256=hashlib.sha256(Path("reconcile.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control={"wrong_rule":"divisible by 4 alone","detected":wrong},limitations="Strict UTC-midnight window admission only; no date arithmetic output, timezone/offset, native invocation, deployment or source authenticity."),sort_keys=True,indent=2))
