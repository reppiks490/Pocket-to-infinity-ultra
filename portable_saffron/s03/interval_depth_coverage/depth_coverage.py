"""Explicit half-open coverage timeline for one supplied interval series."""
from fractions import Fraction
import hashlib,json,sys
from pathlib import Path
from interval_depth_ledger import total
PIN="9c6132721778cf11f5620a1401d04a96a5f5ec1161b8b8aa154e818fad7c93c9"
def coverage(a):
    if hashlib.sha256(Path(__file__).with_name("interval_depth_ledger.py").read_bytes()).hexdigest()!=PIN:
        raise ValueError("ledger source differs from reviewed pin")
    ledger=total(a)
    lo,hi=ledger["window"]
    cursor=lo
    segments=[]
    seconds={key:0 for key in ("unsampled_gap","observed_zero","reported_null","observed_positive")}
    def add(s,e,status,i):
        if s==e:return
        segments.append({"start":s,"end":e,"status":status,"interval_id":i})
        seconds[status]+=e-s
    for row in ledger["intervals"]:
        s,e=row["start"],row["end"]
        add(cursor,s,"unsampled_gap",None)
        v=row["depth_mm"]
        status="reported_null" if v is None else ("observed_zero" if Fraction(v)==0 else "observed_positive")
        add(s,e,status,row["id"])
        cursor=e
    add(cursor,hi,"unsampled_gap",None)
    observed=seconds["observed_zero"]+seconds["observed_positive"]
    if (observed,seconds["reported_null"],seconds["unsampled_gap"])!=(ledger["observed_seconds"],ledger["null_seconds"],ledger["gap_seconds"]):
        raise ValueError("coverage reconciliation failed")
    if sum(seconds.values())!=hi-lo:raise ValueError("window reconciliation failed")
    return {"ledger":ledger,"segments":segments,"seconds":seconds,"coverage":{k:str(Fraction(v,hi-lo)) for k,v in (("observed",observed),("reported_null",seconds["reported_null"]),("unsampled_gap",seconds["unsampled_gap"]))},"note":"Supplied half-open interval coverage only. Observed zero is not a missing value; no interpolation or extrapolation."}
if __name__=="__main__":
    print(json.dumps(coverage(json.load(sys.stdin)),ensure_ascii=False,sort_keys=True,indent=2))
