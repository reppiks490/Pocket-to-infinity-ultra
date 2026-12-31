import copy,hashlib,json,platform
from pathlib import Path
from fractions import Fraction
from adapter import normalize
def row(sec,value,sid="SYN-A",**kw):
    p={"time_series_id":sid,"monitoring_location_id":"SYN-SITE","parameter_code":"00060","statistic_id":"00000","unit_of_measure":"ft3/s","time":f"2026-01-01T00:{sec}:00Z","value":value,"approval_status":"Approved","qualifier":None}
    p.update(kw);return {"type":"Feature","properties":p,"geometry":None}
def coll(rows):return {"type":"FeatureCollection","features":rows}
def project(o):
    return {"input":o["input_rows"],"accepted":o["accepted_rows"],"rejected":o["rejected_rows"],"reasons":[[x["index"],x["reason"]] for x in o["rejections"]],"series":[{"id":s["time_series_id"],"count":s["sample_statistics"]["count"],"min":str(Fraction(s["sample_statistics"]["min"])),"max":str(Fraction(s["sample_statistics"]["max"])),"mean":str(Fraction(s["sample_statistics"]["arithmetic_mean_12dp"])),"values":[str(Fraction(x["value"])) for x in s["observations"]]} for s in o["series"]]}
cases=[]
def check(name,rows,expected):
    inp=coll(rows);o=normalize(inp);actual=project(o)
    assert actual==expected,(name,actual,expected)
    assert o["input_rows"]==o["accepted_rows"]+o["rejected_rows"]
    assert sum(x["sample_statistics"]["count"] for x in o["series"])==o["accepted_rows"]
    cases.append({"id":name,"input":inp,"expected":expected,"actual":actual,"status":"PASS"})
def summ(id,values,mean):
    nums=list(map(Fraction,values))
    assert sum(nums)/len(nums)==Fraction(mean)
    return {"id":id,"count":len(nums),"min":str(min(nums)),"max":str(max(nums)),"mean":str(Fraction(mean)),"values":[str(v) for v in nums]}
rows=[row("59","6"),row("01",None),row("00","0"),row("02",""),row("03","900",approval_status="Provisional"),row("04","-3"),row("05","0","SYN-B"),row("06","100","SYN-B",qualifier="Estimated"),row("07","21","SYN-C",approval_status="Unknown")]
missing=row("08","31");del missing["properties"]["qualifier"];rows.append(missing)
not_present=row("09","0");del not_present["properties"]["value"];rows.append(not_present)
expected={"input":11,"accepted":4,"rejected":7,"reasons":[[1,"missing_value"],[3,"missing_value"],[4,"not_approved"],[7,"qualified_or_unknown"],[8,"not_approved"],[9,"qualified_or_unknown"],[10,"missing_value"]],"series":[summ("SYN-A",["0","-3","6"],"1"),summ("SYN-B",["0"],"0")]}
check("mixed-observations-denominator",rows,expected)
wrong=copy.deepcopy(expected);wrong["series"][0]["count"]=11
assert cases[0]["actual"]!=wrong
check("invalid-metadata-duplicate-conservative",[row("00","5"),row("00","7",parameter_code="bad"),row("01","0"),row("02","9","SYN-B")],{"input":4,"accepted":2,"rejected":2,"reasons":[[0,"duplicate_timestamp"],[1,"invalid_code"]],"series":[summ("SYN-A",["0"],"0"),summ("SYN-B",["9"],"9")]})
check("rejected-series-no-false-zero",[row("00",None),row("01",""),row("02",False),row("03","NaN")],{"input":4,"accepted":0,"rejected":4,"reasons":[[0,"missing_value"],[1,"missing_value"],[2,"invalid_value"],[3,"invalid_value"]],"series":[]})
check("empty-collection-no-zero",[ ],{"input":0,"accepted":0,"rejected":0,"reasons":[],"series":[]})
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_alpha_quarry/v2/aq13/adapter.py","ref":"8e2d48777381fa5dc2c4cf44fe44969db477a299","sha256":hashlib.sha256(Path("adapter.py").read_bytes()).hexdigest()},"python":platform.python_version(),"command":"python3 -B verify-sample-denominator.py > sample-denominator-result.json","cases":cases,"summary":{"passed":4,"failed":0},"negative_control":"incorrect full-input denominator rejected","limits":"Fictional supplied observations only; rejected rows are explicit results, not imputed values. No live USGS query, measurement, time weighting, external source verification or deployment."},indent=2))
