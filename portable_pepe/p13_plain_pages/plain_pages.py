"""Paginate caller-prewrapped lines, keeping each heading with its first body line."""
import json,re,sys
def line(x,heading=False):
    if type(x) is not str or len(x)>240 or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]",x) or (heading and not x.strip()):raise ValueError()
    x.encode("utf-8","strict");return x
def paginate(a):
    if type(a) is not dict or set(a)!={"lines_per_page","sections"}:raise ValueError()
    cap,sections=a["lines_per_page"],a["sections"]
    if type(cap) is not int or not 2<=cap<=120 or type(sections) is not list or not 1<=len(sections)<=128:raise ValueError()
    total=0
    for s in sections:
        if type(s) is not dict or set(s)!={"heading","lines"}:raise ValueError()
        line(s["heading"],True)
        if type(s["lines"]) is not list or not 1<=len(s["lines"])<=512:raise ValueError()
        for t in s["lines"]:line(t)
        total+=1+len(s["lines"])
        if total>4096:raise ValueError()
    pages=[[]];locations=[]
    for s in sections:
        if len(pages[-1])+2>cap:pages.append([])
        locations.append({"heading":s["heading"],"page":len(pages),"line":len(pages[-1])+1})
        pages[-1].append(s["heading"])
        for body in s["lines"]:
            if len(pages[-1])==cap:pages.append([])
            pages[-1].append(body)
    return {"pages":pages,"heading_locations":locations,"text":"\f".join("\n".join(p) for p in pages),"scope":"prewrapped logical lines; not physical print measurement"}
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
        print(json.dumps(paginate(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
