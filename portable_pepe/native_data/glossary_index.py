"""Create a literal glossary concordance from labeled, caller-supplied notes."""
import json, sys
def index(payload):
    if type(payload) is not dict or set(payload)!={"notes","terms"}:raise ValueError()
    notes,terms=payload["notes"],payload["terms"]
    if type(notes) is not list or type(terms) is not list or not 1<=len(notes)<=64 or not 1<=len(terms)<=64:raise ValueError()
    if any(type(t) is not str or not 1<=len(t)<=64 or not t.strip() for t in terms) or len(set(terms))!=len(terms):raise ValueError()
    labels=set()
    for note in notes:
        if type(note) is not dict or set(note)!={"label","text"}:raise ValueError()
        label,source=note["label"],note["text"]
        if type(label) is not str or not 1<=len(label)<=128 or label in labels or type(source) is not str or len(source)>8192:raise ValueError()
        label.encode("utf-8","strict");source.encode("utf-8","strict");labels.add(label)
    if sum(len(n["text"]) for n in notes)>65536:raise ValueError()
    result=[];total=0
    for term in terms:
        term.encode("utf-8","strict")
        matches=[]
        for note in notes:
            source=note["text"]; cursor=0
            while True:
                pos=source.find(term,cursor)
                if pos<0:break
                total+=1
                if total>10000:raise ValueError()
                matches.append({"label":note["label"],"start":pos,"end":pos+len(term)})
                cursor=pos+len(term)
        result.append({"term":term,"count":len(matches),"matches":matches})
    return {"offset_unit":"Unicode code points","matching":"literal nonoverlapping case-sensitive","entries":result}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError()
        out[k]=v
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        result=index(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique))
        print(json.dumps(result,ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
