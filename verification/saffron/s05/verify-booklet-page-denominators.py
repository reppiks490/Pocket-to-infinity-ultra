"""Independent denominator controls: original page inventory vs logical padded slots."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction
from booklet_coverage import cover
PIN="7690794923dbd9edb9f7c30b40864e7f3a41bd608778f0e7451a51dc27d7dcb1"
assert hashlib.sha256(Path(__file__).with_name("booklet_coverage.py").read_bytes()).hexdigest()==PIN
def rec(i,t):return {"page":i,"text":t,"sha256":None if t is None else hashlib.sha256(t.encode()).hexdigest()}
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def run(n):
    records=[rec(1,"x")] if n==1 else [rec(1,""),rec(2,None),rec(3," "),rec(n,"🐸")]
    a={"title":"Synthetic","pages":n,"records":records};r=cover(a)
    supplied=len(records);nonnull=sum(x["text"] is not None for x in records);padded=4*((n+3)//4)
    assert r["summary"]["supplied_fraction"]==str(Fraction(supplied,n))
    assert r["summary"]["non_null_fraction"]==str(Fraction(nonnull,n))
    assert r["summary"]["padding"]==padded-n
    assert sum(x["state"]=="padding" for x in r["slots"])==padded-n
    assert (Fraction(supplied,n)==Fraction(supplied,padded))==(n==padded)
    assert (Fraction(nonnull,n)==Fraction(nonnull,padded))==(n==padded)
    return {"original_pages":n,"padded_slots":padded,"supplied_fraction":str(Fraction(supplied,n)),"non_null_fraction":str(Fraction(nonnull,n)),"alternative_padded_denominator":str(Fraction(supplied,padded)),"denominators_differ":n!=padded,"input_sha256":digest(a),"output_sha256":digest(r)}
if __name__=="__main__":print(json.dumps({"source_pr":598,"source_head":"bd4f09f78e762ee46e3c1f030d00e9ba7be13562","source_sha256":PIN,"cases":[run(n) for n in (1,253,254,255,256)],"runtime":sys.version.split()[0],"scope":"Logical page inventory coverage only; padded blank is not missing original page; no physical print claim."},indent=2,sort_keys=True))
