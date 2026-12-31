"""Explicit-offset synthetic elapsed-time composition, not IANA or gauge timezone parsing."""
import datetime as dt,json,hashlib,platform
from pathlib import Path
from gauge_intervals import audit
def run():
    cases=[]
    vectors=[
      ("spring-day",["2026-03-08T00:00:00-06:00","2026-03-09T00:00:00-05:00"],82800,86400,"observed"),
      ("autumn-day",["2026-11-01T00:00:00-05:00","2026-11-02T00:00:00-06:00"],90000,86400,"gap"),
      ("fold-two-instants",["2026-11-01T01:30:00-05:00","2026-11-01T01:30:00-06:00"],3600,3600,"observed"),
      ("spring-cross-gap",["2026-03-08T01:59:59-06:00","2026-03-08T03:00:00-05:00"],1,1,"observed"),
      ("same-instant-different-offset",["2026-11-01T01:30:00-05:00","2026-11-01T00:30:00-06:00"],0,3600,"refusal"),
    ]
    for name,labels,elapsed,limit,status in vectors:
        a,b=[dt.datetime.fromisoformat(x).astimezone(dt.timezone.utc) for x in labels]
        seconds=int((b-a).total_seconds())
        assert seconds==elapsed
        data={"samples":[{"second":0,"epoch":"E","cumulative_micrometres":0},{"second":seconds,"epoch":"E","cumulative_micrometres":7}],"max_gap_seconds":limit}
        if status=="refusal":
            try:audit(data)
            except ValueError:actual="ValueError"
            else:raise AssertionError(name)
            expected="ValueError"
        else:
            expected={"window_seconds":elapsed,"observed_seconds":elapsed if status=="observed" else 0,"observed_micrometres":7 if status=="observed" else 0,"status":status}
            r=audit(data)
            actual={k:r[k] for k in ("window_seconds","observed_seconds","observed_micrometres")}
            actual["status"]=r["intervals"][0]["status"]
            assert actual==expected,(name,actual,expected)
        cases.append({"id":name,"explicit_offsets":labels,"utc":[a.isoformat(),b.isoformat()],"input":data,"expected":expected,"actual":actual,"status":"EXPECTED_REFUSAL" if status=="refusal" else "PASS"})
    assert cases[1]["actual"]["status"]!="observed"
    assert cases[2]["actual"]["window_seconds"]!=0
    return {"source_pin":"db0b6da960390bb640a1d09b0a73bb60f70e61ae","source_sha256":hashlib.sha256(Path(__file__).with_name("gauge_intervals.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"fixed_86400_day":"DETECTED","fold_labels_same_instant":"DETECTED"},"scope":"explicit fixed offsets supplied by fixture, Python conversion outside gauge; no IANA rules, native invocation, rainfall/hazard claim, or deployment tested"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
