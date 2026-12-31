"""Duplicate literal content is not an independent-source claim."""
import hashlib,json,sys
from pathlib import Path
from tag_coverage import cover
from tag_coverage_csv import export_csv,verify_csv
PIN="ef88dc7010841ca71734f9613b09f9a21e980d4288f01ea9b416314d77b19f06"
assert hashlib.sha256(Path(__file__).with_name("tag_coverage.py").read_bytes()).hexdigest()==PIN
assert hashlib.sha256(Path(__file__).with_name("tag_coverage_csv.py").read_bytes()).hexdigest()=="98cc871f69cc29e99a10b841c8d0a14b3a2712822d46d67d65588aa1b76e5083"
def note(i,s):
    return {"id":i,"text":s,"sha256":hashlib.sha256(s.encode()).hexdigest(),"tags":[{"tag":"supplied","start":0,"end":1,"quote":s[0]}]}
def run():
    a={"notes":[note("A","original"),note("B","original"),note("C","other")]}
    r=cover(a);rows=r["rows"];summary=r["tag_summary"][0]
    assert summary["notes_with_anchor"]==3 and summary["anchor_count"]==3
    assert rows[0]["source_sha256"]==rows[1]["source_sha256"]!=rows[2]["source_sha256"]
    hashes={v["source_sha256"] for v in rows}
    assert len(hashes)==2 and summary["notes_with_anchor"]!=len(hashes)
    csv=export_csv(a);assert verify_csv(a,csv)
    bad=json.loads(json.dumps(a));bad["notes"][1]["text"]="changed"
    try:cover(bad)
    except ValueError:pass
    else:raise AssertionError("changed content accepted with stale hash")
    return {"source_pr":583,"source_sha256":PIN,"provided_note_ids":3,"distinct_body_sha256":len(hashes),"explicit_tagged_note_count":3,"explicit_anchor_count":3,"csv_sha256":hashlib.sha256(csv.encode()).hexdigest(),"stale_body_hash_refused":True,"scope":"Equal content digests do not establish source identity or independence. Note count is not independent source count; no authenticity inference.","runtime":sys.version.split()[0]}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
