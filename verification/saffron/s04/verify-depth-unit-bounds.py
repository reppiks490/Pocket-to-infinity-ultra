"""Independent integer-scaled unit boundary oracle for reviewed depth ledger."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction
from interval_depth_ledger import total
PIN="9c6132721778cf11f5620a1401d04a96a5f5ec1161b8b8aa154e818fad7c93c9"
assert hashlib.sha256(Path(__file__).with_name("interval_depth_ledger.py").read_bytes()).hexdigest()==PIN
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def row(i,unit,depth):return {"id":"I"+str(i),"series":"Synthetic","start":i,"end":i+1,"unit":unit,"depth":depth}
def request(rows,end):return {"start_second":0,"end_second":end,"series":"Synthetic","intervals":rows}
def micro(v):
    w,_,f=v.partition(".")
    return int(w)*10**6+int(f.ljust(6,"0"))
def check(label,rows,end):
    a=request(rows,end);r=total(a)
    # Integer numerator in 1/5,000,000 mm units; 1 inch = 127/5 mm.
    expected=sum(micro(x["depth"])*(127 if x["unit"]=="in" else 5) for x in rows)
    actual=Fraction(r["known_depth_mm"])
    assert actual==Fraction(expected,5_000_000)
    assert r["observed_seconds"]==len(rows) and r["null_seconds"]==0
    assert r["gap_seconds"]==end-len(rows)
    assert r["zero_intervals"]==sum(micro(x["depth"])==0 for x in rows)
    assert r["complete"]==(len(rows)==end)
    assert all(Fraction(x["depth_mm"])==Fraction(micro(x["depth"])*(127 if x["unit"]=="in" else 5),5_000_000) for x in r["intervals"])
    assert total(request(list(reversed(rows)),end))==r
    assert actual!=Fraction(expected+1,5_000_000)
    return {"case":label,"input_sha256":digest(a),"result_sha256":digest(r),"count":len(rows),"expected_mm":str(Fraction(expected,5_000_000)),"actual_mm":str(actual),"altered_numerator_rejected":True}
def refuse(a):
    try:total(a)
    except ValueError:return True
    raise AssertionError("inadmissible input accepted")
def main():
    largest="999999999.999999"
    results=[check("maximum-mixed-1024",[row(i,"in" if i%2 else "mm",largest) for i in range(1024)],1024),
        check("smallest-mixed-1024",[row(i,"in" if i%2 else "mm","0.000001") for i in range(1024)],1024),
        check("known-zero-and-smallest-gap",[row(0,"in","0"),row(1,"in","0.000001"),row(2,"mm","0.000001")],4),
        check("exact-unit-equivalence",[row(0,"in","5"),row(1,"mm","127")],2)]
    bad=[request([row(i,"mm","0") for i in range(1025)],1025),request([row(0,"in","1000000000")],1),request([row(0,"in","0.0000001")],1),request([row(0,"cm","1")],1)]
    assert all(refuse(a) for a in bad)
    return {"source_sha256":PIN,"source_commit":"63c979ba2947a2a0d543e421f247fc14d03aea6b","runtime":sys.version.split()[0],"tests":results,"refusals":[{"input_sha256":digest(a),"accepted":False} for a in bad],"scope":"Direct ordinary function, synthetic amounts only; no environmental observation, prediction, or host invocation."}
if __name__=="__main__":print(json.dumps(main(),sort_keys=True,indent=2))
