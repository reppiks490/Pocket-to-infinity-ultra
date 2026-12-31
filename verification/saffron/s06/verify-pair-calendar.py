import copy,hashlib,json,platform
from pathlib import Path
from tide_pair import calculate
sha=lambda b:hashlib.sha256(b).hexdigest()
def packet(start,end,labels):
    ctx={"station":"0000000","datum":"MLLW","units":"metric","time_zone":"gmt","window_start":start,"window_end":end}
    return {"observed":{"context":dict(ctx,product="water_level"),"response":{"data":[{"t":t,"v":"1","q":"v","s":"0","f":"0,0,0,0"} for t in labels]}},"predicted":{"context":dict(ctx,product="predictions"),"response":{"predictions":[{"t":t,"v":"1"} for t in labels]}}}
def run(p):
    b=json.dumps(p,sort_keys=True,separators=(",",":")).encode();r=calculate(p,b);assert r["input_sha256"]==sha(b)
    return {"start":r["window_start_utc"],"end_exclusive":r["window_end_exclusive_utc"],"matches":[v["time_utc"] for v in r["pairs"]],"observed_reasons":r["observed_accounting"]["reason_counts"],"predicted_reasons":r["predicted_accounting"]["reason_counts"],"matched":r["matched_count"],"bias":r["bias_exact"],"mae":r["mae_exact"]}
utc=lambda s:s.replace(" ","T")+"Z"
cases=[]
for name,start,middle,end in [
 ("nonleap-century","1900-02-28 23:54","1900-03-01 00:00","1900-03-01 00:06"),
 ("leap-century-enter","2000-02-28 23:54","2000-02-29 00:00","2000-02-29 00:06"),
 ("leap-century-exit","2000-02-29 23:54","2000-03-01 00:00","2000-03-01 00:06"),
 ("nonleap-2100","2100-02-28 23:54","2100-03-01 00:00","2100-03-01 00:06"),
 ("proleptic-lower","0001-01-01 00:00","0001-01-01 00:06","0001-01-01 00:12"),
 ("upper-year-boundary","9999-12-31 23:42","9999-12-31 23:48","9999-12-31 23:54")]:
    p=packet(start,end,[end,middle,start])
    expected={"start":utc(start),"end_exclusive":utc(end),"matches":[utc(start),utc(middle)],"observed_reasons":{"outside_or_off_grid":1},"predicted_reasons":{"outside_or_off_grid":1},"matched":2,"bias":"0/1","mae":"0/1"}
    actual=run(p);assert actual==expected,(name,actual,expected)
    cases.append({"id":name,"input":p,"expected":expected,"actual":actual,"status":"PASS"})
for label in ["1900-02-29 00:00","2100-02-29 00:00"]:
    p=packet(label,label.replace("00:00","00:06"),[])
    try:run(p)
    except ValueError as e:
        assert str(e)=="invalid_time";cases.append({"id":"invalid-"+label[:4],"input":p,"expected":"invalid_time","actual":str(e),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(label)
wrong=copy.deepcopy(cases[0]["expected"]);wrong["matches"].append(wrong["end_exclusive"])
assert wrong!=cases[0]["actual"]
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_alpha_quarry/v2/aq13/noaa_tide_pair/tide_pair.py","ref":"8e2d48777381fa5dc2c4cf44fe44969db477a299","sha256":sha(Path("tide_pair.py").read_bytes())},"python":platform.python_version(),"command":"python3 -B verify-pair-calendar.py > pair-calendar-result.json","cases":cases,"summary":{"passed":8,"failed":0,"positive":6,"refusals":2},"negative_control":"incorrect inclusive end would create third pair","limits":"Synthetic fixed GMT civil-date labels; no actual NOAA data, historical coverage, local zone, DST, navigation or deployment."},indent=2))
