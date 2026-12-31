import hashlib,json,platform
from pathlib import Path
from discharge_volume import calculate
sha=lambda b:hashlib.sha256(b).hexdigest()
def row(t,v):
    return {"type":"Feature","properties":{"time_series_id":"SYN-A","monitoring_location_id":"SYN-SITE","parameter_code":"00060","statistic_id":"00000","unit_of_measure":"m3/s","time":t,"value":v,"approval_status":"Approved","qualifier":None}}
def packet(rows,gap):
    return {"model":"linear_between_adjacent_accepted_samples","max_gap_seconds":gap,"collection":{"type":"FeatureCollection","features":[row(t,v) for t,v in rows]}}
def run(p):
    raw=json.dumps(p,sort_keys=True,separators=(",",":")).encode();o=calculate(p,raw);assert o["input_sha256"]==sha(raw)
    return {"included":o["included_seconds_exact"],"omitted":o["omitted_seconds_exact"],"volume":o["included_volume_exact"],"intervals":[[i["start_utc"],i["end_utc"],i["duration_seconds_exact"],i["status"]] for i in o["intervals"]],"row_reasons":o["row_reason_counts"]}
cases=[]
def test(name,p,e):
    a=run(p);assert a==e,(name,a,e)
    cases.append({"id":name,"input":p,"expected":e,"actual":a,"status":"PASS"})
start="2026-11-01T06:30:00.000000Z";end="2026-11-01T07:30:00.000000Z"
rows=[("2026-11-01T01:30:00-06:00","3"),("2026-11-01T01:30:00-05:00","1")]
test("same-wall-time-distinct-explicit-offsets",packet(rows,3600),{"included":"3600/1","omitted":"0/1","volume":"7200/1","intervals":[[start,end,"3600/1","included"]],"row_reasons":{"accepted":2}})
test("gap-one-second-below",packet(rows,3599),{"included":"0/1","omitted":"3600/1","volume":None,"intervals":[[start,end,"3600/1","gap_exceeds_limit"]],"row_reasons":{"accepted":2}})
test("gap-one-microsecond-over",packet([("2026-11-01T01:30:00-05:00","1"),("2026-11-01T01:30:00.000001-06:00","3")],3600),{"included":"0/1","omitted":"3600000001/1000000","volume":None,"intervals":[[start,"2026-11-01T07:30:00.000001Z","3600000001/1000000","gap_exceeds_limit"]],"row_reasons":{"accepted":2}})
test("cross-date-offset-equivalent-duplicate",packet([("2026-01-02T00:00:00+14:00","1"),("2026-01-01T10:00:00Z","2"),("2026-01-01T10:00:01Z","0")],1),{"included":"0/1","omitted":"1/1","volume":None,"intervals":[["2026-01-01T10:00:00.000000Z","2026-01-01T10:00:01.000000Z","1/1","rejected_endpoint"]],"row_reasons":{"duplicate_timestamp":2,"accepted":1}})
p=packet([("2026-01-02T00:00:00+14:01","1")],1)
try:run(p)
except ValueError as e:
    assert str(e)=="invalid_time";cases.append({"id":"offset-outside-14-hour-limit","input":p,"expected":"invalid_time","actual":str(e),"status":"EXPECTED_REFUSAL"})
else:raise AssertionError("invalid offset accepted")
assert cases[0]["actual"]["included"]!="0/1" # wall-clock subtraction would produce zero
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_alpha_quarry/v2/aq13/discharge_volume/discharge_volume.py","ref":"8e2d48777381fa5dc2c4cf44fe44969db477a299","sha256":sha(Path("discharge_volume.py").read_bytes())},"python":platform.python_version(),"command":"python3 -B verify-explicit-offset-gaps.py > explicit-offset-gaps-result.json","cases":cases,"summary":{"passed":5,"failed":0,"positive":4,"refusals":1},"negative_control":"wall-time subtraction would wrongly report zero","limits":"Fixed explicit UTC offsets only; does not authenticate a named zone, DST law, IANA data, actual measurements or deployment."},indent=2))
