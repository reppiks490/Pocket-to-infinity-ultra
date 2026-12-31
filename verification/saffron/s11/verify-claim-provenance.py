import json,hashlib,platform
from pathlib import Path
from date_claim_compare import reconcile
def row(i,e,s,d):return {"identity":i,"event":e,"source":s,"date":d}
def snap(i,e,state,dates,missing,sources):
    return {"identity":i,"event":e,"state":state,"possible_intersection":dates,"missing_date_count":missing,"sources":sources,"verified_publication_date":None}
def run():
    a=[row("A","online","b","2026-02"),row("A","print","b","2026-03"),row("A","online","a","2026-02-10"),row("B","online","b",None),row("B","print","b",None)]
    expected=[snap("A","online","overlap",["2026-02-10","2026-02-10"],0,["a","b"]),snap("A","print","single_dated_claim",["2026-03-01","2026-03-31"],0,["b"]),snap("B","online","no_dated_claims",None,1,["b"]),snap("B","print","no_dated_claims",None,1,["b"])]
    b=[row("C","print","a","2026-02-10"),row("C","print","b","2026-02-10"),row("C","print","c","2026-02-11"),row("C","print","d",None)]
    eb=[snap("C","print","disjoint",None,1,["a","b","c","d"])]
    c=[row("X","print","Source","2026"),row("X","print","source","2026"),row("X","print","source ",None)]
    ec=[snap("X","print","same_interval",["2026-01-01","2026-12-31"],1,["Source","source","source "])]
    d=[row("D","print","a","2026-02"),row("D","print","b",None)]
    ed=[snap("D","print","single_dated_claim",["2026-02-01","2026-02-28"],1,["a","b"])]
    cases=[]
    for name,rows,expected in [("source-event-identity",a,expected),("majority-not-truth",b,eb),("literal-source-labels",c,ec),("missing-not-vote",d,ed)]:
        result=reconcile({"claims":rows})
        actual=[{**{k:g[k] for k in ("identity","event","state","possible_intersection","missing_date_count","verified_publication_date")},"sources":[z["source"] for z in g["claims"]]} for g in result["groups"]]
        assert actual==expected
        assert reconcile({"claims":list(reversed(rows))})==result
        original={(z["identity"],z["event"],z["source"]):z["date"] for z in rows}
        assert all(original[g["identity"],g["event"],z["source"]]==z["date"] for g in result["groups"] for z in g["claims"])
        cases.append({"id":name,"input":{"claims":rows},"expected":expected,"actual":actual,"order_independent":True,"literal_date_retained":True,"status":"PASS"})
    for name,rows in [
        ("duplicate-null-and-dated",[row("A","online","s",None),row("A","online","s","2026")]),
        ("duplicate-different-precision",[row("A","online","s","2026"),row("A","online","s","2026-02")]),
        ("missing-date-field",[{"identity":"A","event":"online","source":"s"}]),
    ]:
        try:reconcile({"claims":rows})
        except ValueError as exc:actual=str(exc)
        else:raise AssertionError(name)
        expected="invalid claim" if name=="missing-date-field" else "duplicate source claim"
        assert actual==expected
        cases.append({"id":name,"input":{"claims":rows},"expected":expected,"actual":actual,"status":"EXPECTED_REFUSAL"})
    assert cases[1]["actual"][0]["verified_publication_date"] is None and cases[1]["actual"][0]["state"]=="disjoint"
    assert len(cases[2]["actual"][0]["sources"])==3
    return {"source_pin":"db0b6da960390bb640a1d09b0a73bb60f70e61ae","source_sha256":hashlib.sha256(Path(__file__).with_name("date_claim_compare.py").read_bytes()).hexdigest(),"python":platform.python_version(),"cases":cases,"countercontrols":{"majority_as_verified_date":"DETECTED","normalize_source_labels":"DETECTED"},"scope":"supplied metadata only, no actual publication truth, freshness or external source authentication"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
