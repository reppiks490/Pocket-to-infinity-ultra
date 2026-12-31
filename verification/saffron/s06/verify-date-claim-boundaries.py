import hashlib,json,sys,platform
from pathlib import Path
from date_claim_compare import reconcile
SOURCE=Path(__file__).with_name("date_claim_compare.py")
def claim(src,day):return {"identity":"synthetic","event":"published","source":src,"date":day}
def run():
    vectors=[
      ("lower-limit",["0001","0001-01","0001-01-01"],"overlap",["0001-01-01","0001-01-01"]),
      ("upper-limit",["9999","9999-12","9999-12-31"],"overlap",["9999-12-31","9999-12-31"]),
      ("century-1900",["1900","1900-02"],"overlap",["1900-02-01","1900-02-28"]),
      ("century-2000",["2000","2000-02"],"overlap",["2000-02-01","2000-02-29"]),
      ("century-2100",["2100","2100-02"],"overlap",["2100-02-01","2100-02-28"]),
      ("touch-inclusive",["2000-02","2000-02-29"],"overlap",["2000-02-29","2000-02-29"]),
      ("one-day-disjoint",["2000-02","2000-03-01"],"disjoint",None),
      ("year-month-disjoint",["1999","2000-01"],"disjoint",None),
      ("same-leap-month",["2400-02","2400-02",None],"same_interval",["2400-02-01","2400-02-29"]),
    ]
    cases=[]
    for name,dates,state,intersection in vectors:
        a={"claims":[claim("source-"+str(i),d) for i,d in enumerate(dates)]}
        expected={"state":state,"possible_intersection":intersection,"missing_date_count":dates.count(None),"verified_publication_date":None}
        result=reconcile(a)["groups"][0]
        actual={k:result[k] for k in expected}
        assert actual==expected,(name,actual,expected)
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"status":"PASS"})
    for value in ["0000","10000","1900-02-29","2100-02-29","2000-04-31","2000-2","2000-00"]:
        a={"claims":[claim("source-a",value)]}
        try:reconcile(a)
        except ValueError as exc:cases.append({"id":"invalid-"+value,"input":a,"expected":"ValueError","actual":type(exc).__name__,"status":"EXPECTED_REFUSAL"})
        else:raise AssertionError(value)
    wrong={"state":"overlap","possible_intersection":["1900-02-01","1900-02-29"],"missing_date_count":0,"verified_publication_date":None}
    assert cases[2]["actual"]!=wrong
    assert cases[5]["actual"]["possible_intersection"] is not None
    return {"source_pin":"db0b6da960390bb640a1d09b0a73bb60f70e61ae","source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"incorrect_1900_leap":"DETECTED","exclusive_endpoint":"DETECTED"},"scope":"standalone direct source fixtures; no native host or publication-date truth verified"}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
