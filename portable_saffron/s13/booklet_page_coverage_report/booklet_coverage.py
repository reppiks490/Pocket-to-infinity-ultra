"""Explicit supplied-page quality coverage mapped to a logical booklet plan."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction
from booklet_sheet_plan import plan
PIN="1b2ca8adf1c54b85adebe89cc75708f44cdb259cf3ea0d37426afb5291474c3b"
def cover(a):
    if hashlib.sha256(Path(__file__).with_name("booklet_sheet_plan.py").read_bytes()).hexdigest()!=PIN:raise ValueError("plan source mismatch")
    if type(a) is not dict or set(a)!={"title","pages","records"}:raise ValueError("expected page inventory")
    p=plan({"title":a["title"],"pages":a["pages"]});n=p["pages"];records=a["records"]
    if type(records) is not list or len(records)>n:raise ValueError("record bounds")
    known={}
    for r in records:
        if type(r) is not dict or set(r)!={"page","text","sha256"}:raise ValueError("invalid page record")
        i,t,h=r["page"],r["text"],r["sha256"]
        if type(i) is not int or not 1<=i<=n or i in known:raise ValueError("invalid or duplicate page")
        if t is None:
            if h is not None:raise ValueError("null text must have null hash")
            state="reported_null";length=bytes_=None
        else:
            if type(t) is not str or len(t)>8192 or any(0xd800<=ord(c)<=0xdfff for c in t) or type(h) is not str or hashlib.sha256(t.encode("utf-8")).hexdigest()!=h:
                raise ValueError("invalid text or stale source hash")
            state="empty" if t=="" else "whitespace" if not t.strip() else "text"
            length=len(t);bytes_=len(t.encode("utf-8"))
        known[i]={"page":i,"state":state,"source_sha256":h,"codepoints":length,"utf8_bytes":bytes_}
    pages=[known.get(i,{"page":i,"state":"not_supplied","source_sha256":None,"codepoints":None,"utf8_bytes":None}) for i in range(1,n+1)]
    by_page={v["page"]:v for v in pages};slots=[]
    for sheet in p["sheets"]:
        for pos in ("front_left","front_right","back_left","back_right"):
            i=sheet[pos]
            data={"page":None,"state":"padding","source_sha256":None,"codepoints":None,"utf8_bytes":None} if i is None else by_page[i]
            slots.append({"sheet":sheet["sheet"],"position":pos,**data})
    counts={k:sum(v["state"]==k for v in pages) for k in ("not_supplied","reported_null","empty","whitespace","text")}
    summary={"original_pages":n,"supplied_records":len(known),**counts,"padding":p["blank_pages"],"non_null_fraction":str(Fraction(counts["empty"]+counts["whitespace"]+counts["text"],n)),"supplied_fraction":str(Fraction(len(known),n))}
    if sorted(v["page"] for v in slots if v["page"] is not None)!=list(range(1,n+1)):raise ValueError("logical placement mismatch")
    return {"title":a["title"],"plan":p,"pages":pages,"slots":slots,"summary":summary,"scope":"Logical placement and caller-supplied text coverage only. Missing original record, null, empty, whitespace and padded blank are distinct. Digests verify supplied text bytes, not physical pages, printer fit or publication."}
if __name__=="__main__":print(json.dumps(cover(json.load(sys.stdin)),ensure_ascii=False,sort_keys=True,indent=2))
