import json,hashlib,platform
from pathlib import Path
from shared_workdays import compare
def cal(i,w,op=(),cl=()):return {"id":i,"weekdays":list(w),"open":list(op),"closed":list(cl)}
ALL=list(range(1,8))
def summarize(r,focus):
    return {"days":len(r["days"]),"shared_count":r["shared_count"],"open_counts":r["open_counts"],"first_shared":r["shared_dates"][0] if r["shared_dates"] else None,"last_shared":r["shared_dates"][-1] if r["shared_dates"] else None,"focus":{d:next((x["shared"] for x in r["days"] if x["date"]==d),None) for d in focus}}
def run():
    cases=[]
    vectors=[
      ("leap-century-366","2000-01-01","2000-12-31",[cal("A",ALL,cl=["2000-12-31"]),cal("B",[1],op=["2000-02-29"])],["2000-02-29","2000-12-31"],{"days":366,"shared_count":53,"open_counts":{"A":365,"B":53},"first_shared":"2000-01-03","last_shared":"2000-12-25","focus":{"2000-02-29":True,"2000-12-31":False}}),
      ("nonleap-century-365","1900-01-01","1900-12-31",[cal("A",ALL,cl=["1900-01-01"]),cal("B",[1])],["1900-01-01","1900-02-29","1900-12-31"],{"days":365,"shared_count":52,"open_counts":{"A":364,"B":53},"first_shared":"1900-01-08","last_shared":"1900-12-31","focus":{"1900-01-01":False,"1900-02-29":None,"1900-12-31":True}}),
      ("lower-bound-two-days","0001-01-01","0001-01-02",[cal("A",[1,2]),cal("B",[],op=["0001-01-02"])],["0001-01-01","0001-01-02"],{"days":2,"shared_count":1,"open_counts":{"A":2,"B":1},"first_shared":"0001-01-02","last_shared":"0001-01-02","focus":{"0001-01-01":False,"0001-01-02":True}}),
      ("upper-bound-two-days","9999-12-30","9999-12-31",[cal("A",ALL),cal("B",[],op=["9999-12-31"])],["9999-12-30","9999-12-31"],{"days":2,"shared_count":1,"open_counts":{"A":2,"B":1},"first_shared":"9999-12-31","last_shared":"9999-12-31","focus":{"9999-12-30":False,"9999-12-31":True}}),
    ]
    for name,start,end,cals,focus,expected in vectors:
        a={"start":start,"end":end,"calendars":cals};r=compare(a);actual=summarize(r,focus)
        assert actual==expected,(name,actual,expected)
        assert r["days"][0]["date"]==start and r["days"][-1]["date"]==end
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"status":"PASS"})
    for name,a,expected in [
      ("range-367",{"start":"2000-01-01","end":"2001-01-01","calendars":[cal("A",ALL),cal("B",ALL)]},"Invalid range"),
      ("before-window-exception",{"start":"9999-12-30","end":"9999-12-31","calendars":[cal("A",ALL,op=["9999-12-29"]),cal("B",ALL)]},"Duplicate or out-of-window exception"),
      ("nonleap-invalid-exception",{"start":"1900-01-01","end":"1900-12-31","calendars":[cal("A",ALL,op=["1900-02-29"]),cal("B",ALL)]},None),
    ]:
        try:compare(a)
        except ValueError as exc:actual=str(exc)
        else:raise AssertionError(name)
        if expected is not None:assert actual==expected
        else:expected="ValueError";actual="ValueError"
        cases.append({"id":name,"input":a,"expected":expected,"actual":actual,"status":"EXPECTED_REFUSAL"})
    assert cases[0]["actual"]["days"]!=365 and cases[1]["actual"]["days"]!=366
    assert cases[0]["actual"]["shared_count"]!=52
    return {"source_pin":"64cee0bbf864a68bc83098841e2e5c7b6b606d55","source_sha256":hashlib.sha256(Path(__file__).with_name("shared_workdays.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"century_always_leap_or_never_leap":"DETECTED","ignore_explicit_open":"DETECTED"},"scope":"fictional Gregorian dates and input calendars only; no live calendar or scheduling or native host"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
