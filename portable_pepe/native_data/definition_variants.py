"""Group explicit glossary definitions by exact term and literal text."""
import json,sys
def text(x,lim):
    if type(x) is not str or not x.strip() or len(x)>lim:raise ValueError()
    x.encode("utf-8","strict");return x
def variants(a):
    if type(a) is not dict or set(a)!={"records"}:raise ValueError()
    rows=a["records"]
    if type(rows) is not list or not 1<=len(rows)<=512:raise ValueError()
    groups={};seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"term","definition","source_label"}:raise ValueError()
        t=text(r["term"],128);d=text(r["definition"],2048);s=text(r["source_label"],128)
        if (t,s) in seen:raise ValueError()
        seen.add((t,s));groups.setdefault(t,{}).setdefault(d,[]).append(s)
    records=[]
    for t,defs in groups.items():
        records.append({"term":t,"literal_variant_count":len(defs),"review_needed":len(defs)>1,"variants":[{"definition":d,"source_labels":labels} for d,labels in defs.items()]})
    return {"terms":records,"source_records":len(rows),"terms_with_literal_variants":sum(x["review_needed"] for x in records),"scope":"exact literal grouping; no semantic conflict or truth inference"}
def unique(p):
    d={}
    for k,v in p:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(variants(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
