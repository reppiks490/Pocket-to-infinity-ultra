"""Exact supplied-note prevalence vs repeated-anchor share, independent denominator control."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction
from tag_coverage import cover
PIN="ef88dc7010841ca71734f9613b09f9a21e980d4288f01ea9b416314d77b19f06"
assert hashlib.sha256(Path(__file__).with_name("tag_coverage.py").read_bytes()).hexdigest()==PIN
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def note(i,n,tag):
    body="x"*n
    return {"id":"N"+str(i).zfill(2),"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":tag,"start":j,"end":j+1,"quote":"x"} for j in range(n)]}
def run(others):
    a={"notes":[note(0,64,"A")]+[note(i,int(i<=others),"B") for i in range(1,64)]}
    r=cover(a);expected=[(1,64),(others,others)]
    assert r["summary"]["tagged_notes"]==1+others
    result=[]
    for t,(n,anchors) in zip(r["tag_summary"],expected):
        assert t["notes_with_anchor"]==n and t["anchor_count"]==anchors and t["supplied_note_fraction"]==str(Fraction(n,64))
        share=Fraction(anchors,64+others)
        assert share!=Fraction(n,64)
        result.append({"tag":t["tag"],"supplied_note_fraction":t["supplied_note_fraction"],"anchor_share":str(share),"wrong_anchor_denominator_disconfirmed":True})
    assert r["summary"]["anchors"]==64+others
    return {"other_notes_with_anchor":others,"input_sha256":digest(a),"output_sha256":digest(r),"tagged_note_fraction":r["summary"]["tagged_note_fraction"],"comparison":result}
if __name__=="__main__":print(json.dumps({"source_pr":583,"source_head":"3a7908d8ebb6afc2288692b852eb2d9ee04cc1e2","source_sha256":PIN,"cases":[run(63),run(1)],"runtime":sys.version.split()[0],"scope":"Literal supplied anchors only, not topic prevalence or semantic truth."},indent=2,sort_keys=True))
