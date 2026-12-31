"""Inert long-form CSV for literal tag coverage summary; full JSON retains anchors."""
import csv,hashlib,io,json,sys
from pathlib import Path
from tag_coverage import cover
PIN="ef88dc7010841ca71734f9613b09f9a21e980d4288f01ea9b416314d77b19f06"
HEADER=("kind","note_id","tag","body_state","source_sha256","codepoints","utf8_bytes","anchor_count","distinct_supplied_tags","notes_with_anchor","notes_without_anchor","supplied_note_fraction","metric","value")
def enc(v):
    if v is None:return "n:"
    if type(v) is int:return "i:"+str(v)
    if type(v) is str:return "s:"+v
    raise ValueError("unsupported field")
def export_csv(a):
    if hashlib.sha256(Path(__file__).with_name("tag_coverage.py").read_bytes()).hexdigest()!=PIN:raise ValueError("coverage source differs")
    r=cover(a)
    digest=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    def row(**kw):w.writerow([enc(kw.get(k)) for k in HEADER])
    for key,value in {"schema":"anchored-tag-coverage-v1",**r["summary"],"canonical_coverage_sha256":digest}.items():
        row(kind="meta",metric=key,value=value)
    for n in r["rows"]:
        row(kind="note",note_id=n["note_id"],body_state=n["body_state"],source_sha256=n["source_sha256"],codepoints=n["codepoints"],utf8_bytes=n["utf8_bytes"],anchor_count=n["anchor_count"],distinct_supplied_tags=n["distinct_supplied_tags"])
    for t in r["tag_summary"]:
        row(kind="tag",tag=t["tag"],anchor_count=t["anchor_count"],notes_with_anchor=t["notes_with_anchor"],notes_without_anchor=t["notes_without_anchor"],supplied_note_fraction=t["supplied_note_fraction"])
    for n in r["rows"]:
        for tag,count in zip(r["columns"],n["counts"]):
            row(kind="cell",note_id=n["note_id"],tag=tag,anchor_count=count)
    return s.getvalue()
def verify_csv(a,s):
    """Verify summary against original supplied notes; no source-body reconstruction."""
    if type(s) is not str or len(s)>1_000_000 or export_csv(a)!=s:raise ValueError("noncanonical or changed summary")
    return True
if __name__=="__main__":
    sys.stdout.buffer.write(export_csv(json.load(sys.stdin)).encode("utf-8"))
