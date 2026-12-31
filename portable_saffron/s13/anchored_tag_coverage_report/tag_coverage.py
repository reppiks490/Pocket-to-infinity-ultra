"""Literal anchored tag coverage matrix; zero means no supplied anchor, not negative evidence."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction
from anchored_tag_index import index
PIN="867817eba151d882fc1b96491f62c75a116d65a6eb42012cd6de40f957f017eb"
def cover(a):
    if hashlib.sha256(Path(__file__).with_name("anchored_tag_index.py").read_bytes()).hexdigest()!=PIN:raise ValueError("source mismatch")
    ix=index(a);cols=[t["tag"] for t in ix["tags"]]
    rows=[];bytag={t["tag"]:{} for t in ix["tags"]}
    for t in ix["tags"]:
        for x in t["anchors"]:
            bytag[t["tag"]][x["note_id"]]=bytag[t["tag"]].get(x["note_id"],0)+1
    for n in sorted(a["notes"],key=lambda x:x["id"]):
        body=n["text"];counts=[bytag[tag].get(n["id"],0) for tag in cols]
        state="empty" if body=="" else "whitespace" if not body.strip() else "text"
        rows.append({"note_id":n["id"],"source_sha256":n["sha256"],"body_state":state,"codepoints":len(body),"utf8_bytes":len(body.encode("utf-8")),"counts":counts,"anchor_count":sum(counts),"distinct_supplied_tags":sum(v>0 for v in counts)})
    size=len(rows);tagged=sum(n["anchor_count"]>0 for n in rows)
    summary={"notes":size,"tagged_notes":tagged,"untagged_notes":size-tagged,"empty_notes":sum(n["body_state"]=="empty" for n in rows),"whitespace_notes":sum(n["body_state"]=="whitespace" for n in rows),"text_notes":sum(n["body_state"]=="text" for n in rows),"tagged_note_fraction":str(Fraction(tagged,size)),"anchors":sum(n["anchor_count"] for n in rows)}
    tags=[{"tag":t["tag"],"notes_with_anchor":t["note_count"],"anchor_count":len(t["anchors"]),"notes_without_anchor":size-t["note_count"],"supplied_note_fraction":str(Fraction(t["note_count"],size))} for t in ix["tags"]]
    if sum(t["anchor_count"] for t in tags)!=summary["anchors"] or summary["anchors"]!=ix["anchor_count"]:raise ValueError("coverage mismatch")
    return {"columns":cols,"rows":rows,"summary":summary,"tag_summary":tags,"anchor_index":ix,"scope":"Only caller-supplied literal tag anchors. Zero means no supplied anchor for this note and tag, not absence of a topic. Body states describe supplied text only; no inference, matching, or imputation."}
if __name__=="__main__":print(json.dumps(cover(json.load(sys.stdin)),sort_keys=True,ensure_ascii=False,indent=2))
