"""Independent coverage denominator controls: duration vs row count."""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction
import json,sys
from depth_coverage import coverage
assert sha256(Path(__file__).with_name("depth_coverage.py").read_bytes()).hexdigest()=="71a9a1ed3686c7e4332904eacac04a11abba0abf7813e590b7ad1490fbb6dd25"
def digest(x):return sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def row(i,s,e,d):return {"id":i,"series":"Synthetic","start":s,"end":e,"unit":"mm","depth":d}
def test(label,rows,obs,null,gap,observed_rows):
    a={"start_second":0,"end_second":100,"series":"Synthetic","intervals":rows}
    r=coverage(a)
    assert r["coverage"]=={"observed":str(Fraction(obs,100)),"reported_null":str(Fraction(null,100)),"unsampled_gap":str(Fraction(gap,100))}
    assert sum(Fraction(x) for x in r["coverage"].values())==1
    row_rate=None if not rows else str(Fraction(observed_rows,len(rows)))
    if row_rate is not None:assert row_rate!=r["coverage"]["observed"]
    return {"id":label,"input_sha256":digest(a),"result_sha256":digest(r),"time_coverage":r["coverage"],"observed_row_fraction":row_rate,"known_depth_mm":r["ledger"]["known_depth_mm"]}
def main():
    return {"runtime":sys.version.split()[0],"source_pr":565,"source_head":"a228b1c2c4773d7a4f41a071c894120309feae8f","cases":[
        test("short-observed-long-null",[row("A",0,1,"2"),row("B",1,100,None)],1,99,0,1),
        test("long-observed-short-null",[row("A",0,99,"0"),row("B",99,100,None)],99,1,0,1),
        test("short-observed-unsampled-gap",[row("A",0,1,"0")],1,0,99,1),
        test("all-unsampled",[],0,0,100,0)],"scope":"Duration weighting, not volume rate or inference. Observed row fraction is a separate denominator; no silent imputation."}
if __name__=="__main__":print(json.dumps(main(),sort_keys=True,indent=2))
