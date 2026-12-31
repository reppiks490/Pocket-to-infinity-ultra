"""Reviewed v11 explicit-offset invariance using synthetic UTC intervals."""
from pathlib import Path
import hashlib,sys,json
from datetime import datetime,timedelta
p=Path(sys.argv[1]).resolve()
assert hashlib.sha256(p.read_bytes()).hexdigest()=="2926d420930fd9ed6955da26a06f6088217645243c4d580e57287292c076a381"
sys.path.insert(0,str(p.parent))
import saffron_offset_overlap as tool
def stamp(utc,minutes):
    local=utc+timedelta(minutes=minutes)
    sign="+" if minutes>=0 else "-"
    h,m=divmod(abs(minutes),60)
    return local.strftime("%Y-%m-%dT%H:%M:%S")+f"{sign}{h:02d}:{m:02d}"
a0=datetime(2000,2,29,23,45);a1=a0+timedelta(seconds=3601)
b0=a0+timedelta(seconds=1800);b1=a1+timedelta(seconds=1800)
cases=[];wrong=0
for m in range(-840,841,15):
    # Different explicit offsets at the start/end; this is not a named zone.
    x={"a":{"start":stamp(a0,m),"end":stamp(a1,-m)},"b":{"start":stamp(b0,-m),"end":stamp(b1,m)}}
    r=tool.evaluate(json.dumps(x,separators=(",",":")).encode())
    expected_wall_a=3601-120*m;expected_wall_b=3601+120*m
    assert r["a"]["elapsed_seconds"]==r["b"]["elapsed_seconds"]==3601
    assert r["a"]["wall_label_difference_seconds"]==expected_wall_a
    assert r["b"]["wall_label_difference_seconds"]==expected_wall_b
    assert r["intersection_seconds"]==1801
    assert r["intersection"]=={"start":b0.isoformat()+"Z","end":a1.isoformat()+"Z"}
    wrong+=expected_wall_a!=3601
    cases.append({"offset_minutes":m,"actual":[r["a"]["elapsed_seconds"],r["b"]["elapsed_seconds"],r["a"]["wall_label_difference_seconds"],r["b"]["wall_label_difference_seconds"],r["intersection_seconds"],r["intersection"]["start"],r["intersection"]["end"]],"expected":[3601,3601,expected_wall_a,expected_wall_b,1801,b0.isoformat()+"Z",a1.isoformat()+"Z"]})
assert wrong==112
for v in ("-00:00","+14:01"):
    x={"a":{"start":"2000-02-29T23:45:00"+v,"end":"2000-03-01T00:45:01Z"},"b":{"start":"2000-02-29T23:45:00Z","end":"2000-03-01T00:45:01Z"}}
    try:tool.evaluate(json.dumps(x).encode())
    except ValueError as e:assert "offset" in str(e)
    else:raise AssertionError("unsupported offset accepted")
print(json.dumps({"schema":"saffron-v11-offset-invariance","source_commit":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9","source_sha256":"2926d420930fd9ed6955da26a06f6088217645243c4d580e57287292c076a381","grade":"actual isolated direct source","cases":cases,"positive_cases":113,"refusals":2,"wrong_wall_elapsed_cases":wrong,"limitations":"Supplied explicit offsets only. No IANA historical zone rules, no installed host or deployment."},separators=(",",":"),sort_keys=True))
